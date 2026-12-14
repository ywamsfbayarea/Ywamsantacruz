"""Audit and back up the existing ywamsantacruz.com website.

Runs on a GitHub Actions runner (the cloud dev sessions can't reach the site) from
.github/workflows/audit-source.yml, and can also be run by hand on any computer:

    pip install requests beautifulsoup4 lxml
    python3 tools/audit/crawl.py                       # crawl https://ywamsantacruz.com
    python3 tools/audit/crawl.py --base http://localhost:8000 --out /tmp/a   # test run

It discovers every internal page (links + sitemaps + WordPress/Squarespace JSON where available), saves the raw HTML,
every image/document the pages use, the stylesheets (for colours and fonts), and writes an inventory:

    audit/inventory.json    one entry per URL: status, redirects, title, description, canonical, headings, images,
                            links, forms (field names only, never values), iframes, scripts, documents, analytics IDs
    audit/external-links.json  every outside link with its HTTP status (broken-link report)
    audit/headers.json      response headers of the home page (security header audit)
    audit/platform.json     detected platform / generator
    audit/source/           raw backup: pages/, files/ (images, PDFs), css/, api/ (CMS JSON)

Only public pages are fetched. Nothing is posted to any form. Requests are spaced out to be gentle on the old host.
"""
import argparse, concurrent.futures as cf, hashlib, json, os, re, sys, time, urllib.parse
import requests
from bs4 import BeautifulSoup

UA = 'Mozilla/5.0 (compatible; YWAM-SantaCruz-Migration-Audit/1.0)'
DOC_EXT = ('.pdf', '.doc', '.docx', '.ppt', '.pptx', '.xls', '.xlsx', '.odt', '.rtf', '.txt', '.zip', '.mp3', '.m4a')
IMG_EXT = ('.jpg', '.jpeg', '.png', '.gif', '.webp', '.avif', '.svg', '.ico', '.bmp', '.tif', '.tiff')
VID_EXT = ('.mp4', '.mov', '.webm', '.m4v')
# Outside hosts that serve this site's own media (downloaded as part of the backup)
MEDIA_HOSTS = re.compile(r'(squarespace-cdn\.com|static1\.squarespace\.com|sqspcdn\.com|wixstatic\.com|'
                         r'i[0-3]\.wp\.com|files\.wordpress\.com|wp\.com/.*/uploads|googleusercontent\.com|'
                         r'cloudfront\.net|amazonaws\.com|img1\.wsimg\.com|weebly\.com|editmysite\.com|'
                         r'ctfassets\.net|imgix\.net|cdn\.shopify\.com|webflow\.com|website-files\.com)', re.I)
SKIP_PATH = re.compile(r'(/wp-admin|/wp-login|xmlrpc\.php|replytocom=|/cart|/account|/checkout|/commerce/|'
                       r'/config|/feed/?$|/comments/feed|\?share=|/wp-json/oembed|/trackback/?$|/s/|action=)', re.I)
DONATION = re.compile(r'clickandpledge|connect\.clickandpledge|givebutter|paypal|donorbox|tithe\.ly|pushpay|'
                      r'stripe\.com|givelively|planningcenter.*giving|ywam\.org/give|/donat|/give', re.I)
APPLICATION = re.compile(r'jotform|forms\.gle|docs\.google\.com/forms|typeform|cognitoforms|wufoo|formstack|'
                         r'ywam\.org/.*apply|apply|application|registration|register|luma\.com|eventbrite|'
                         r'planningcenter|breezechms|tally\.so|fillout', re.I)
SOCIAL = re.compile(r'facebook\.com|instagram\.com|youtube\.com|youtu\.be|vimeo\.com|twitter\.com|x\.com/|'
                    r'tiktok\.com|linkedin\.com|spotify\.com|podcasts\.apple\.com|threads\.net', re.I)
ANALYTICS = re.compile(r'\b(G-[A-Z0-9]{6,12}|UA-\d{4,10}-\d{1,4}|GTM-[A-Z0-9]{4,10}|AW-\d{6,12})\b')
VERIFY_META = ('google-site-verification', 'msvalidate.01', 'facebook-domain-verification', 'p:domain_verify',
               'yandex-verification')


class Crawler:
    def __init__(self, base, out, aliases, max_pages, delay, check_external):
        self.base = base.rstrip('/')
        u = urllib.parse.urlparse(self.base)
        self.scheme, self.host = u.scheme, u.netloc.lower()
        self.hosts = {self.host} | {a.lower() for a in aliases}
        bare = self.host[4:] if self.host.startswith('www.') else self.host
        self.hosts |= {bare, 'www.' + bare}
        self.out, self.max_pages, self.delay, self.check_external = out, max_pages, delay, check_external
        self.s = requests.Session()
        self.s.headers['User-Agent'] = UA
        self.queue, self.seen, self.pages, self.assets = [], set(), {}, {}
        self.external = {}       # url -> set(found on)
        self.css_done = set()
        self.last, self.rate_limited = 0.0, 0
        self.media_library = {}
        self.platform = {}
        for d in ('source/pages', 'source/files', 'source/css', 'source/api'):
            os.makedirs(os.path.join(out, d), exist_ok=True)

    # ------------------------------------------------------------------ helpers
    def internal(self, url):
        return urllib.parse.urlparse(url).netloc.lower() in self.hosts

    def norm(self, url, ref=None):
        if not url: return None
        url = url.strip()
        if url.startswith(('mailto:', 'tel:', 'sms:', 'javascript:', 'data:', '#')): return None
        url = urllib.parse.urljoin(ref or self.base + '/', url)
        p = urllib.parse.urlparse(url)
        if p.scheme not in ('http', 'https'): return None
        p = p._replace(fragment='')
        if p.netloc.lower() in self.hosts:
            p = p._replace(scheme=self.scheme, netloc=self.host, path=p.path or '/')
            q = urllib.parse.parse_qsl(p.query, keep_blank_values=True)
            # Keep only queries that select content (pagination, post ids, categories); drop tracking/sharing.
            q = [(k, v) for k, v in q if k in ('p', 'page_id', 'paged', 'page', 'offset', 'cat', 'category', 'tag',
                                                'author', 'month', 'year')]
            p = p._replace(query=urllib.parse.urlencode(q))
        return urllib.parse.urlunparse(p)

    def get(self, url, **kw):
        """Every request goes through here: at most one request per `delay` seconds to the old host (its LiteSpeed
        rate limiter answers 429 to anything faster), and 429/503 answers wait for Retry-After and try again."""
        internal = self.internal(url)
        for attempt in range(6):
            if internal:
                wait = self.last + self.delay - time.time()
                if wait > 0: time.sleep(wait)
                self.last = time.time()
            try:
                r = self.s.get(url, timeout=40, **kw)
            except requests.RequestException as e:
                if attempt >= 2:
                    print('  FAIL', url, e, file=sys.stderr); return None
                time.sleep(5); continue
            if r.status_code in (429, 503) and internal and attempt < 5:
                try: ra = int(r.headers.get('retry-after', '0'))
                except ValueError: ra = 0
                pause = max(ra, 30 * (attempt + 1))
                self.rate_limited += 1
                print('  %d on %s; waiting %ds' % (r.status_code, url, pause), flush=True)
                if self.rate_limited == 1:
                    json.dump({'status': r.status_code, 'headers': dict(r.headers), 'body': r.text[:3000]},
                              open(os.path.join(self.out, 'rate-limit-sample.json'), 'w'), indent=1)
                time.sleep(pause); continue
            if 'charset' not in r.headers.get('content-type', '').lower(): r.encoding = 'utf-8'
            return r
        return r

    def local_name(self, url, kind):
        p = urllib.parse.urlparse(url)
        path = urllib.parse.unquote(p.path)
        if kind == 'page':
            path = path.strip('/') or 'index'
            if p.query: path += '__' + re.sub(r'[^A-Za-z0-9=_-]+', '_', p.query)
            return os.path.join('source/pages', re.sub(r'[^A-Za-z0-9._/-]+', '_', path), 'index.html')
        host = p.netloc.lower()
        path = re.sub(r'[^A-Za-z0-9._/-]+', '_', path.lstrip('/')) or 'file'
        if p.query and not self.internal(url):
            path += '__' + hashlib.sha1(p.query.encode()).hexdigest()[:8]
        sub = 'source/css' if kind == 'css' else 'source/files'
        return os.path.join(sub, host, path)

    def enqueue(self, url, ref=None):
        u = self.norm(url, ref)
        if not u or u in self.seen: return
        if not self.internal(u):
            if ref is not None: self.external.setdefault(u, set()).add(ref)
            return
        if SKIP_PATH.search(u): return
        low = urllib.parse.urlparse(u).path.lower()
        if low.endswith(IMG_EXT + DOC_EXT + VID_EXT):
            self.add_asset(u, ref); return
        self.seen.add(u); self.queue.append((u, ref))

    def add_asset(self, url, ref, kind='file'):
        a = self.assets.setdefault(url, {'url': url, 'kind': kind, 'found_on': []})
        if ref and ref not in a['found_on'] and len(a['found_on']) < 25: a['found_on'].append(ref)

    # ------------------------------------------------------------------ discovery
    def discover(self):
        r = self.get(self.base + '/robots.txt')
        sitemaps = []
        if r is not None and r.ok and 'text' in r.headers.get('content-type', ''):
            open(os.path.join(self.out, 'source/robots.txt'), 'w').write(r.text)
            sitemaps += re.findall(r'(?im)^\s*sitemap:\s*(\S+)', r.text)
        sitemaps += [self.base + p for p in ('/sitemap.xml', '/sitemap_index.xml', '/wp-sitemap.xml', '/page-sitemap.xml',
                                             '/post-sitemap.xml')]
        done, found = set(), []
        while sitemaps:
            sm = sitemaps.pop(0)
            if sm in done: continue
            done.add(sm)
            r = self.get(sm)
            if r is None or not r.ok or '<' not in r.text[:200]: continue
            fn = os.path.join(self.out, 'source/sitemaps', re.sub(r'[^A-Za-z0-9._-]+', '_', sm.split('://', 1)[-1]))
            os.makedirs(os.path.dirname(fn), exist_ok=True)
            open(fn, 'w').write(r.text)
            locs = re.findall(r'<loc>\s*(?:<!\[CDATA\[)?\s*([^<\]\s]+)', r.text)
            for loc in locs:
                if re.search(r'sitemap[^/]*\.xml', loc): sitemaps.append(loc)
                else: found.append(loc)
        self.sitemap_urls = sorted(set(self.norm(u) or u for u in found))
        print('sitemap URLs:', len(self.sitemap_urls))
        self.enqueue(self.base + '/')
        for u in self.sitemap_urls: self.enqueue(u)

    def cms_api(self):
        """WordPress REST API dump (cleanest source of posts/pages/media) when the site is WordPress."""
        r = self.get(self.base + '/wp-json/')
        if r is None or not r.ok or 'json' not in r.headers.get('content-type', ''): return
        self.platform['wordpress_rest'] = True
        api = os.path.join(self.out, 'source/api')
        json.dump(r.json(), open(os.path.join(api, 'wp-json-index.json'), 'w'), indent=1)
        # This repository is public: only what the live site already publishes on its pages goes in. The media library
        # is summarised (counts by type), not downloaded: it can hold files that were never linked from a page.
        # No users, no comments. A complete private backup is the host's cPanel backup (docs/BACKUP-AND-ROLLBACK.md).
        for kind in ('pages', 'posts', 'media', 'categories', 'tags', 'project', 'project_category'):
            items, page = [], 1
            while page < 50:
                r = self.get('%s/wp-json/wp/v2/%s?per_page=100&page=%d' % (self.base, kind, page))
                if r is None or not r.ok: break
                try: data = r.json()
                except ValueError: break
                if not isinstance(data, list) or not data: break
                items += data; page += 1
                if page > int(r.headers.get('X-WP-TotalPages', '1')): break
            if items:
                if kind == 'media':
                    self.media_library = {i.get('source_url'): {'id': i.get('id'), 'mime': i.get('mime_type'),
                                          'alt': i.get('alt_text'), 'post': i.get('post'),
                                          'w': (i.get('media_details') or {}).get('width'),
                                          'h': (i.get('media_details') or {}).get('height')} for i in items}
                    by = {}
                    for i in items: by[i.get('mime_type')] = by.get(i.get('mime_type'), 0) + 1
                    json.dump({'total': len(items), 'by_type': by}, open(os.path.join(api, 'wp-media-summary.json'), 'w'), indent=1)
                    print('wp-json media', len(items)); continue
                for i in items:                 # author ids only, never author details
                    i.pop('_links', None)
                json.dump(items, open(os.path.join(api, 'wp-%s.json' % kind), 'w'), indent=1)
                print('wp-json', kind, len(items))
                for i in items:
                    if kind in ('pages', 'posts') and i.get('link'): self.enqueue(i['link'])

    # ------------------------------------------------------------------ page parsing
    def parse(self, url, html, rec):
        soup = BeautifulSoup(html, 'lxml')
        meta = lambda **kw: (soup.find('meta', attrs=kw) or {}).get('content')
        rec['title'] = soup.title.get_text(' ', strip=True) if soup.title else ''
        rec['description'] = meta(name='description') or ''
        can = soup.find('link', rel='canonical')
        rec['canonical'] = can.get('href') if can else ''
        rec['robots'] = meta(name='robots') or ''
        rec['og'] = {m.get('property'): m.get('content') for m in soup.find_all('meta', property=re.compile('^og:'))}
        rec['generator'] = meta(name='generator') or ''
        rec['verification'] = {n: meta(name=n) for n in VERIFY_META if meta(name=n)}
        rec['lang'] = (soup.html or {}).get('lang', '') if soup.html else ''
        rec['h1'] = [h.get_text(' ', strip=True) for h in soup.find_all('h1')][:5]
        rec['headings'] = [(h.name, h.get_text(' ', strip=True)[:120]) for h in soup.find_all(['h2', 'h3'])][:60]
        rec['json_ld'] = [s.string[:3000] for s in soup.find_all('script', type='application/ld+json') if s.string]
        body = soup.body or soup
        text = body.get_text(' ', strip=True)
        rec['words'] = len(text.split())
        rec['text_sample'] = text[:600]
        rec['year_mentions'] = sorted(set(re.findall(r'\b20[0-3]\d\b', text)))
        rec['prices'] = sorted(set(re.findall(r'\$\s?\d[\d,]*(?:\.\d\d)?', text)))[:40]
        links, imgs = [], []
        for a in soup.find_all('a', href=True):
            href = a['href'].strip()
            label = a.get_text(' ', strip=True)[:100] or (a.get('aria-label') or '')
            links.append({'href': href, 'text': label})
            if href.startswith(('mailto:', 'tel:')): continue
            self.enqueue(href, url)
            full = self.norm(href, url)
            if full and urllib.parse.urlparse(full).path.lower().endswith(DOC_EXT):
                self.add_asset(full, url, 'document')
        rec['links'] = links
        rec['mailto'] = sorted({l['href'] for l in links if l['href'].startswith('mailto:')})
        rec['tel'] = sorted({l['href'] for l in links if l['href'].startswith('tel:')})
        rec['donation_links'] = [l for l in links if DONATION.search(l['href'])]
        rec['application_links'] = [l for l in links if APPLICATION.search(l['href'])
                                    and not l['href'].startswith(('mailto:', 'tel:'))]
        rec['social_links'] = sorted({l['href'] for l in links if SOCIAL.search(l['href'])})

        def img_url(u):
            full = self.norm(u, url)
            if not full: return None
            if self.internal(full) or MEDIA_HOSTS.search(full): self.add_asset(full, url, 'image')
            return full
        for im in soup.find_all(['img', 'source']):
            cands = [im.get(k) for k in ('src', 'data-src', 'data-lazy-src', 'data-image', 'data-orig-file',
                                          'data-large-file', 'data-original')]
            for ss in (im.get('srcset'), im.get('data-srcset'), im.get('data-lazy-srcset')):
                if ss: cands += [c.strip().split(' ')[0] for c in ss.split(',') if c.strip()]
            full = [img_url(c) for c in cands if c and not c.startswith('data:')]
            full = [f for f in full if f]
            if im.name == 'img':
                imgs.append({'src': full[0] if full else '', 'all': sorted(set(full))[:12], 'alt': im.get('alt'),
                             'w': im.get('width'), 'h': im.get('height')})
        for el in soup.find_all(style=re.compile(r'url\(')):
            for u in re.findall(r'url\(\s*[\'"]?([^\'")]+)', el['style']):
                f = img_url(u)
                if f: imgs.append({'src': f, 'alt': None, 'background': True})
        for el in soup.find_all(attrs={'data-bg': True}):
            f = img_url(el['data-bg'])
            if f: imgs.append({'src': f, 'alt': None, 'background': True})
        rec['images'] = imgs
        rec['images_missing_alt'] = sum(1 for i in imgs if not i.get('background') and not (i.get('alt') or '').strip())
        rec['iframes'] = [f.get('src') or f.get('data-src') or '' for f in soup.find_all('iframe')]
        rec['videos'] = [v.get('src') or (v.find('source') or {}).get('src') for v in soup.find_all('video')]
        for v in rec['videos']:
            f = self.norm(v, url) if v else None
            if f and (self.internal(f) or MEDIA_HOSTS.search(f)): self.add_asset(f, url, 'video')
        forms = []
        for f in soup.find_all('form'):
            fields = []
            for inp in f.find_all(['input', 'textarea', 'select']):
                t = inp.get('type', inp.name)
                if t in ('hidden',) and not re.search(r'(form|recaptcha|turnstile|honeypot)', inp.get('name', ''), re.I):
                    fields.append({'type': 'hidden', 'name': inp.get('name')}); continue
                lab = ''
                if inp.get('id'):
                    l = soup.find('label', attrs={'for': inp['id']})
                    if l: lab = l.get_text(' ', strip=True)
                fields.append({'type': t, 'name': inp.get('name'), 'label': lab or inp.get('placeholder') or
                               inp.get('aria-label') or '', 'required': inp.has_attr('required')})
            forms.append({'action': f.get('action'), 'method': (f.get('method') or 'get').lower(), 'id': f.get('id'),
                          'class': ' '.join(f.get('class', [])), 'fields': fields})
        rec['forms'] = forms
        scripts = [s.get('src') for s in soup.find_all('script', src=True)]
        rec['script_hosts'] = sorted({urllib.parse.urlparse(self.norm(s, url) or '').netloc for s in scripts} - {''})
        rec['analytics_ids'] = sorted(set(ANALYTICS.findall(html)))
        rec['embeds'] = sorted({urllib.parse.urlparse(i).netloc for i in rec['iframes'] if i})
        # Stylesheets: saved once each (for colours/fonts) and their url() assets (fonts, backgrounds)
        for l in soup.find_all('link', rel=lambda v: v and 'stylesheet' in v, href=True):
            self.fetch_css(self.norm(l['href'], url))
        for st in soup.find_all('style'):
            for u in re.findall(r'url\(\s*[\'"]?([^\'")]+)', st.get_text()):
                if not u.startswith('data:'): img_url(u)
        nav = soup.find('nav') or soup.find(attrs={'role': 'navigation'}) or soup.find('header')
        rec['nav_sample'] = [(a.get_text(' ', strip=True), a.get('href')) for a in (nav.find_all('a', href=True) if nav else [])][:120]
        # Pagination links that only exist as rel=next
        for l in soup.find_all('link', rel='next', href=True): self.enqueue(l['href'], url)

    def fetch_css(self, url):
        if not url or url in self.css_done or len(self.css_done) > 80: return
        self.css_done.add(url)
        r = self.get(url)
        if r is None or not r.ok: return
        fn = os.path.join(self.out, self.local_name(url, 'css'))
        if not fn.endswith('.css'): fn += '.css'
        os.makedirs(os.path.dirname(fn), exist_ok=True)
        open(fn, 'w', encoding='utf-8', errors='replace').write(r.text)
        for u in re.findall(r'url\(\s*[\'"]?([^\'")]+)', r.text):
            if u.startswith('data:'): continue
            f = self.norm(u, url)
            if f and (self.internal(f) or MEDIA_HOSTS.search(f)): self.add_asset(f, url, 'css-asset')
        for u in re.findall(r'@import\s+(?:url\()?[\'"]?([^\'")\s;]+)', r.text):
            self.fetch_css(self.norm(u, url))

    # ------------------------------------------------------------------ crawl
    def crawl(self):
        n = 0
        while self.queue and n < self.max_pages:
            url, ref = self.queue.pop(0)
            n += 1
            rec = {'url': url, 'found_on': ref, 'redirects': []}
            cur, r = url, None
            for _ in range(10):
                r = self.get(cur, allow_redirects=False)
                if r is None: break
                if r.status_code in (301, 302, 303, 307, 308) and r.headers.get('location'):
                    nxt = urllib.parse.urljoin(cur, r.headers['location'])
                    rec['redirects'].append({'status': r.status_code, 'from': cur, 'to': nxt})
                    cur = nxt
                    if not self.internal(cur): break
                    continue
                break
            rec['final_url'] = cur
            rec['status'] = r.status_code if r is not None else 0
            ctype = r.headers.get('content-type', '') if r is not None else ''
            rec['content_type'] = ctype
            print('[%d/%d] %s %s  (%s, %d rate-limit waits so far)' % (n, n + len(self.queue), rec['status'], url,
                  time.strftime('%H:%M:%S'), self.rate_limited), flush=True)
            if r is not None and r.ok and 'html' in ctype and self.internal(cur):
                if n == 1:
                    json.dump(dict(r.headers), open(os.path.join(self.out, 'headers.json'), 'w'), indent=1)
                ncur = self.norm(cur)
                if ncur != url and ncur in self.pages:
                    rec['duplicate_of'] = ncur
                else:
                    if ncur != url: self.seen.add(ncur)
                    fn = os.path.join(self.out, self.local_name(cur, 'page'))
                    os.makedirs(os.path.dirname(fn), exist_ok=True)
                    open(fn, 'w', encoding='utf-8').write(r.text)
                    rec['saved_as'] = os.path.relpath(fn, self.out)
                    try: self.parse(cur, r.text, rec)
                    except Exception as e: rec['parse_error'] = repr(e)
                    self.squarespace_json(cur, rec)
            elif r is not None and r.ok and self.internal(cur):
                self.add_asset(cur, ref, 'linked-file')
            self.pages[url] = rec
            if n % 25 == 0: self.write()     # progress survives an interrupted run
        if self.queue: print('STOPPED at max pages; not crawled:', len(self.queue))
        self.not_crawled = [u for u, _ in self.queue]

    def squarespace_json(self, url, rec):
        if 'squarespace' not in (rec.get('generator', '') + ' '.join(rec.get('script_hosts', []))).lower(): return
        self.platform['squarespace'] = True
        sep = '&' if '?' in url else '?'
        r = self.get(url + sep + 'format=json')
        if r is not None and r.ok and 'json' in r.headers.get('content-type', ''):
            fn = os.path.join(self.out, self.local_name(url, 'page')).replace('index.html', 'page.json')
            open(fn, 'w').write(r.text)

    # ------------------------------------------------------------------ assets + external links
    def download_assets(self):
        ok = fail = 0
        for u, a in self.assets.items():
            m = self.media_library.get(u)
            if m: a['library'] = m
        for url, a in sorted(self.assets.items()):
            if not url: continue
            fn = os.path.join(self.out, self.local_name(url, 'file'))
            a['saved_as'] = os.path.relpath(fn, self.out)
            if os.path.exists(fn): ok += 1; continue
            try:
                r = self.get(url, stream=True) if self.internal(url) else self.s.get(url, timeout=60, stream=True)
                if r is None: raise RuntimeError('no response')
                a['status'] = r.status_code
                a['content_type'] = r.headers.get('content-type', '')
                if not r.ok: fail += 1; a.pop('saved_as'); continue
                size, chunks = 0, []
                for c in r.iter_content(65536):
                    size += len(c); chunks.append(c)
                    if size > 40_000_000: break
                a['bytes'] = size
                if size > 40_000_000: a['skipped'] = 'larger than 40 MB'; a.pop('saved_as'); continue
                os.makedirs(os.path.dirname(fn), exist_ok=True)
                open(fn, 'wb').write(b''.join(chunks)); ok += 1
            except Exception as e:
                a['error'] = repr(e); a.pop('saved_as', None); fail += 1
        print('assets saved:', ok, 'failed:', fail)

    def check_links(self):
        def check(u):
            try:
                r = self.s.head(u, timeout=20, allow_redirects=True)
                if r.status_code in (403, 405, 400, 404, 429, 500, 501) or r.status_code >= 500:
                    r = self.s.get(u, timeout=25, allow_redirects=True, stream=True)
                return u, r.status_code, r.url
            except Exception as e:
                return u, 0, repr(e)[:200]
        results = {}
        if self.check_external:
            with cf.ThreadPoolExecutor(8) as ex:
                for u, st, final in ex.map(check, sorted(self.external)):
                    results[u] = {'status': st, 'final': final, 'found_on': sorted(self.external[u])[:20]}
        else:
            results = {u: {'status': None, 'found_on': sorted(v)[:20]} for u, v in self.external.items()}
        json.dump(results, open(os.path.join(self.out, 'external-links.json'), 'w'), indent=1, sort_keys=True)
        bad = {u: v for u, v in results.items() if v['status'] is not None and not (200 <= v['status'] < 400)}
        print('external links:', len(results), 'problems:', len(bad))

    def write(self):
        gens = sorted({p.get('generator') for p in self.pages.values() if p.get('generator')})
        hosts = sorted({h for p in self.pages.values() for h in p.get('script_hosts', [])})
        self.platform['rate_limited_responses'] = self.rate_limited
        self.platform.update({'generators': gens, 'script_hosts': hosts,
                              'pages_crawled': len(self.pages), 'sitemap_urls': len(getattr(self, 'sitemap_urls', [])),
                              'not_crawled': getattr(self, 'not_crawled', []),
                              'crawled_at': time.strftime('%Y-%m-%dT%H:%M:%SZ', time.gmtime()), 'base': self.base})
        json.dump(self.platform, open(os.path.join(self.out, 'platform.json'), 'w'), indent=1)
        json.dump({'pages': self.pages, 'assets': self.assets, 'sitemap': getattr(self, 'sitemap_urls', [])},
                  open(os.path.join(self.out, 'inventory.json'), 'w'), indent=1, sort_keys=True)
        # Human-readable summary
        L = ['# ywamsantacruz.com inventory (%s)' % self.platform['crawled_at'], '',
             'Platform: %s' % (', '.join(gens) or 'unknown'), '',
             '| Status | URL | Title | Words | Images | Forms |', '|---|---|---|---|---|---|']
        for u, p in sorted(self.pages.items()):
            L.append('| %s | %s | %s | %s | %s | %s |' % (
                p['status'] if not p['redirects'] else '%s→%s' % (p['redirects'][0]['status'], p['final_url']),
                u, (p.get('title') or '').replace('|', '/')[:70], p.get('words', ''), len(p.get('images', [])),
                len(p.get('forms', []))))
        L += ['', 'Assets: %d' % len(self.assets)]
        open(os.path.join(self.out, 'inventory.md'), 'w').write('\n'.join(L) + '\n')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--base', default='https://ywamsantacruz.com')
    ap.add_argument('--alias', action='append', default=[], help='other host names of the same site')
    ap.add_argument('--out', default=os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
        os.path.abspath(__file__)))), 'audit'))
    ap.add_argument('--max-pages', type=int, default=3000)
    ap.add_argument('--delay', type=float, default=2.0)
    ap.add_argument('--no-external', action='store_true')
    a = ap.parse_args()
    c = Crawler(a.base, a.out, a.alias, a.max_pages, a.delay, not a.no_external)
    # Follow the home page's own redirect (e.g. apex -> www) so internal links match.
    r = c.get(c.base + '/')
    if r is not None and r.url and urllib.parse.urlparse(r.url).netloc.lower() != c.host:
        print('home redirects to', r.url)
        c.platform['home_redirect'] = r.url
        c = Crawler(r.url.split('://')[0] + '://' + urllib.parse.urlparse(r.url).netloc, a.out,
                    a.alias + [c.host], a.max_pages, a.delay, not a.no_external)
        c.platform['home_redirect'] = r.url
    c.discover()
    c.cms_api()
    c.crawl()
    c.download_assets()
    c.check_links()
    c.write()


if __name__ == '__main__':
    main()
