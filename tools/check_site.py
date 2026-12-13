"""Checks every built page in _site/ for the basics search engines, screen readers and browsers need. Run after build.py.

    python3 tools/check_site.py          # exit code 1 if anything is an ERROR (warnings are listed but don't fail)

ERROR:   no <title>, no canonical, broken JSON-LD, an <img> without alt, http:// resources (mixed content),
         leftovers from the Bay Area site, a page missing from the sitemap
WARNING: no meta description, not exactly one <h1>, description over 160 characters
"""
import html, json, os, re, sys
from html.parser import HTMLParser

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, os.environ.get('OUT', '_site'))


class P(HTMLParser):
    def __init__(self):
        super().__init__()
        self.title = None; self.in_title = False; self.desc = None; self.canon = None; self.h1 = 0
        self.imgs_no_alt = 0; self.ld = []; self.in_ld = False; self.mixed = []; self.robots = ''
    def handle_starttag(self, t, a):
        a = dict(a)
        if t == 'title': self.in_title = True; self.title = ''
        if t == 'meta' and a.get('name') == 'description': self.desc = a.get('content') or ''
        if t == 'meta' and a.get('name') == 'robots': self.robots = a.get('content') or ''
        if t == 'link' and a.get('rel') == 'canonical': self.canon = a.get('href')
        if t == 'h1': self.h1 += 1
        if t == 'img' and 'alt' not in a: self.imgs_no_alt += 1
        if t == 'script' and a.get('type') == 'application/ld+json': self.in_ld = True; self.ld.append('')
        for k in ('src', 'href', 'srcset'):
            v = a.get(k) or ''
            if v.startswith('http://') and t in ('img', 'script', 'iframe', 'source', 'link') and a.get('rel') != 'canonical':
                self.mixed.append(v)
    def handle_endtag(self, t):
        if t == 'title': self.in_title = False
        if t == 'script': self.in_ld = False
    def handle_data(self, d):
        if self.in_title: self.title += d
        if self.in_ld: self.ld[-1] += d


errors, warnings, pages = [], [], 0
sitemap = open(os.path.join(OUT, 'sitemap.xml'), encoding='utf-8').read() if os.path.exists(os.path.join(OUT, 'sitemap.xml')) else ''
for d, _, files in os.walk(OUT):
    if '/admin' in d or '/uploads' in d: continue
    for f in files:
        if not f.endswith('.html'): continue
        path = os.path.join(d, f); rel = os.path.relpath(path, OUT)
        s = open(path, encoding='utf-8').read()
        if 'http-equiv="refresh"' in s: continue          # redirect stubs
        pages += 1
        p = P(); p.feed(s)
        if not (p.title or '').strip(): errors.append((rel, 'no <title>'))
        if not p.canon: errors.append((rel, 'no canonical link'))
        if p.imgs_no_alt: errors.append((rel, '%d <img> without alt' % p.imgs_no_alt))
        for j in p.ld:
            try: json.loads(j)
            except ValueError as e: errors.append((rel, 'JSON-LD does not parse: %s' % e))
        if p.mixed: errors.append((rel, 'http:// resources: %s' % ', '.join(p.mixed[:3])))
        if re.search(r'ywamsfbayarea\.org|San Francisco Bay Area', s): errors.append((rel, 'mentions the Bay Area site'))
        if not (p.desc or '').strip(): warnings.append((rel, 'no meta description'))
        elif len(p.desc) > 160: warnings.append((rel, 'description is %d characters (Google shows ~155)' % len(p.desc)))
        if p.h1 != 1 and rel != '404.html': warnings.append((rel, '%d <h1> headings' % p.h1))
        if sitemap and rel != '404.html' and 'noindex' not in p.robots and p.canon and html.escape(p.canon) not in sitemap:
            errors.append((rel, 'not in sitemap.xml'))
for rel, m in sorted(warnings): print('WARNING', rel, '-', m)
for rel, m in sorted(errors): print('ERROR  ', rel, '-', m)
print('%d pages checked: %d errors, %d warnings' % (pages, len(errors), len(warnings)))
sys.exit(1 if errors else 0)
