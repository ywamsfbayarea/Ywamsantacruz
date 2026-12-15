"""Site generator for ywamsantacruz.com (adapted from the ywamsfbayarea.org generator).

content/settings.json + content/schools.json + content/pages/*.json  ->  _site/  (plain HTML, published by GitHub Pages)

    python3 build.py                 # build into _site/
    BASE=/website/ python3 build.py  # when served from a sub-folder (e.g. username.github.io/website/)
    python3 -m http.server -d _site 8000

Every value that comes from content/ goes through esc()/url() (text, links) or photo() (images): the admin page
is used by non-developers, so nothing they type can break a page or add a script. The only exception is the
"code" block, which only administrators can change.
Text, photos and buttons carry data-edit / data-edit-img hooks so the admin's Visual editor can edit them in place.
"""
import urllib.parse, hashlib, html, json, os, re, shutil, sys
from html.parser import HTMLParser
from datetime import date, datetime

ROOT = os.path.dirname(os.path.abspath(__file__))
CONTENT = os.path.join(ROOT, 'content')
OUT = os.path.join(ROOT, os.environ.get('OUT', '_site'))
BASE = os.environ.get('BASE', '/')
SITE_URL = os.environ.get('SITE_URL', 'https://ywamsantacruz.com').rstrip('/')
TODAY = date.fromisoformat(os.environ['BUILD_DATE']) if os.environ.get('BUILD_DATE') else date.today()
INDEXING = os.environ.get('INDEXING', '1') == '1'
SIZES = (400, 800, 1600)
PAGE_TYPES = ('index', 'page', 'list', 'post')
RESERVED = {'admin', 'assets', 'uploads', '404', 'sitemap.xml', 'robots.txt', 'fonts', 'feed'}  # resized photo copies made for phones and normal screens

def esc(s): return html.escape(str(s or ''), quote=True)

def url(href):
    """Links typed in the admin: site paths, https, mailto and tel only."""
    href = str(href or '').strip()
    if not href: return ''
    if re.match(r'^(https?:|mailto:|tel:)', href, re.I): return href
    if href.startswith('#'): return href
    if href.startswith('/'):
        path, _, frag = href.partition('#')
        if path != '/' and not path.endswith('/') and '.' not in path.rsplit('/', 1)[-1]: path += '/'
        return BASE.rstrip('/') + path + ('#' + frag if frag else '')
    return '#'

def asset(p): return BASE + p.lstrip('/')

# ---------------------------------------------------------------- rich text (same rules the admin uses)
TAGS = {'p', 'h1', 'h2', 'h3', 'h4', 'strong', 'em', 'u', 'a', 'br', 'ul', 'ol', 'li', 'blockquote', 's', 'sup', 'sub'}
RENAME = {'b': 'strong', 'i': 'em'}
DROP_WITH_CONTENT = {'script', 'style', 'iframe', 'object', 'embed', 'template', 'noscript', 'textarea', 'title', 'svg', 'math', 'select'}

class _Rich(HTMLParser):
    """Rebuilds rich text from a real HTML parse: only the allowed tags, every text node escaped."""
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.out, self.open, self.skip = [], [], 0
    def handle_starttag(self, tag, attrs):
        tag = RENAME.get(tag, tag)
        if tag in DROP_WITH_CONTENT: self.skip += 1; return
        if self.skip or tag not in TAGS: return
        if tag == 'br': self.out.append('<br>'); return
        a = dict((k, v or '') for k, v in attrs)
        extra = ''
        if tag == 'a':
            extra = ' href="%s"' % esc(url(a.get('href')) or '#')
            if a.get('target') == '_blank': extra += ' target="_blank" rel="noopener"'
        if tag in ('p', 'h1', 'h2', 'h3', 'h4') and a.get('class') in ('ta-center', 'ta-right'): extra += ' class="%s"' % a['class']
        elif tag == 'p' and a.get('class') == 'kicker': extra += ' class="kicker"'   # the small label above a heading
        self.out.append('<%s%s>' % (tag, extra)); self.open.append(tag)
    def handle_startendtag(self, tag, attrs):
        if RENAME.get(tag, tag) == 'br' and not self.skip: self.out.append('<br>')
    def handle_endtag(self, tag):
        tag = RENAME.get(tag, tag)
        if tag in DROP_WITH_CONTENT: self.skip = max(0, self.skip - 1); return
        if self.skip or tag not in self.open: return
        while self.open:
            t = self.open.pop(); self.out.append('</%s>' % t)
            if t == tag: break
    def handle_data(self, data):
        if not self.skip: self.out.append(esc(data).replace('&#x27;', "'").replace('&quot;', '"'))

def rich(s):
    """Re-check rich text from content/ (the admin uses the same allow-list)."""
    p = _Rich(); p.feed(str(s or '')); p.close()
    return ''.join(p.out) + ''.join('</%s>' % t for t in reversed(p.open))

def plain(s): return re.sub(r'<[^>]+>', '', str(s or ''))

# ---------------------------------------------------------------- photos
PHOTO_INFO = {}
PHOTO_SIZE = {}
def photo_variants(rel):
    """uploads/x.jpg -> list of (url, width) incl. resized copies; made once and cached in _cache/."""
    if rel in PHOTO_INFO: return PHOTO_INFO[rel]
    src = os.path.join(CONTENT, rel)
    out = []
    if os.path.exists(src) and rel.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')):
        try:
            from PIL import Image
            im = Image.open(src); w, h = im.size
            for size in SIZES:
                if w <= size * 1.15: continue
                name = 'w%d/%s' % (size, os.path.basename(rel))
                cache = os.path.join(ROOT, '_cache', name)
                if not os.path.exists(cache) or os.path.getmtime(cache) < os.path.getmtime(src):
                    os.makedirs(os.path.dirname(cache), exist_ok=True)
                    small = im.copy(); small.thumbnail((size, size * 4))
                    if cache.lower().endswith(('.jpg', '.jpeg')): small.convert('RGB').save(cache, quality=82, optimize=True, progressive=True)
                    else: small.save(cache, optimize=True)
                webp = os.path.splitext(cache)[0] + '.webp'
                if not os.path.exists(webp) or os.path.getmtime(webp) < os.path.getmtime(src):
                    small = im.copy(); small.thumbnail((size, size * 4))
                    if small.mode not in ('RGB', 'RGBA'): small = small.convert('RGBA' if 'A' in small.getbands() or small.mode == 'P' else 'RGB')
                    small.save(webp, 'WEBP', quality=78, method=5)
                out.append(('uploads/' + os.path.splitext(name)[0] + '.webp', size))
            # the full-size photo as WebP too, so wide screens never fall back to a large JPEG/PNG
            full = os.path.join(ROOT, '_cache', 'wmax', os.path.splitext(os.path.basename(rel))[0] + '.webp')
            if not rel.lower().endswith('.webp') and w <= 2600:
                if not os.path.exists(full) or os.path.getmtime(full) < os.path.getmtime(src):
                    os.makedirs(os.path.dirname(full), exist_ok=True)
                    big = im if im.mode in ('RGB', 'RGBA') else im.convert('RGBA' if 'A' in im.getbands() or im.mode == 'P' else 'RGB')
                    big.save(full, 'WEBP', quality=76, method=5)
                out.append(('uploads/wmax/' + os.path.basename(full), w))
            else:
                out.append((rel, w))
            PHOTO_SIZE[rel] = (w, h)
        except Exception as e:
            print('photo problem', rel, e, file=sys.stderr)
    PHOTO_INFO[rel] = out
    return out

def photo_ok(rel):
    rel = str(rel or '')
    return rel if re.match(r'^uploads/[A-Za-z0-9._/ -]+$', rel) and '..' not in rel else ''

def img_tag(rel, alt='', sizes='100vw', cls='', edit='', lazy=True, extra=''):
    rel = photo_ok(rel)
    if not rel: return ''
    v = photo_variants(rel)
    srcset = ', '.join('%s %dw' % (esc(asset(u)), w) for u, w in v) if len(v) > 1 else ''
    best = rel  # the original (JPEG/PNG) is the fallback for browsers without WebP
    a = ['src="%s"' % esc(asset(best)), 'alt="%s"' % esc(alt)]
    if rel in PHOTO_SIZE: a.append('width="%d" height="%d"' % PHOTO_SIZE[rel])   # reserves space: no layout shift
    if srcset: a += ['srcset="%s"' % srcset, 'sizes="%s"' % sizes]
    if cls: a.append('class="%s"' % cls)
    if lazy: a.append('loading="lazy" decoding="async"')
    else: a.append('fetchpriority="high"')
    if edit: a.append('data-edit-img="%s"' % esc(edit))
    if extra: a.append(extra)
    return '<img %s>' % ' '.join(a)

# ---------------------------------------------------------------- blocks
def E(key): return ' data-edit="%s"' % esc(key) if key else ''

def is_tile(it):
    return isinstance(it, dict) and it.get('t') == 'button' and bool(photo_ok(it.get('image')))

def tile_row(it):
    """A row whose every column holds just one photo button (the old site's DTS track buttons)."""
    cols = it.get('cols') or [] if isinstance(it, dict) and it.get('t') == 'row' else []
    return len(cols) > 1 and all(len(c.get('items') or []) == 1 and is_tile(c['items'][0]) for c in cols)

def render_items(items, key, ctx, width=12, top=False):
    out = []
    tiles = []
    def flush():
        if tiles: out.append('<div class="tiles" style="--n:%d">%s</div>' % (min(len(tiles), 3), ''.join(tiles))); tiles.clear()
    for i, it in enumerate(items or []):
        if is_tile(it):
            tiles.append(render_item(it, '%s.%d' % (key, i), ctx, width)); continue
        if tile_row(it):
            for j, c in enumerate(it['cols']):
                tiles.append(render_item(c['items'][0], '%s.%d.cols.%d.items.0' % (key, i, j), ctx, width))
            continue
        flush()
        h = render_item(it, '%s.%d' % (key, i), ctx, width)
        # On the old site, text, buttons, quotes, forms and lines that ran the full width of a page sat in its middle
        # two thirds; photos, maps and columns kept the full width.
        if top and h and it.get('t') not in ('image', 'map', 'row', 'spacer'):
            h = '<div class="nw">%s</div>' % h
        out.append(h)
    flush()
    return ''.join(out)

def is_btnmap(it):
    """A row with a photo in one column and only buttons (and spacers) in two or more others, like the Places map
    with a region button on each side. These get evenly sized buttons, and on smaller screens the photo then a grid of buttons."""
    if not isinstance(it, dict) or it.get('t') != 'row': return False
    img = btn = 0
    for c in it.get('cols') or []:
        kinds = {x.get('t') for x in (c.get('items') or []) if isinstance(x, dict)}
        if 'image' in kinds: img += 1
        elif kinds and kinds <= {'button', 'spacer'} and 'button' in kinds: btn += 1
        elif kinds: return False
    return img == 1 and btn >= 2

def render_item(it, key, ctx, width):
    t = it.get('t')
    fl = ''
    if it.get('float') in ('left', 'right'):
        fl = ' fl-%s" style="--span:%d' % (it['float'], int(it.get('span') or 6))
    if t == 'row':
        total = sum(int(c.get('span') or 1) for c in it.get('cols', [])) or 12
        cols = ''.join('<div class="col" style="--g:%d">%s</div>' % (
            int(c.get('span') or 1), render_items(c.get('items'), '%s.cols.%d.items' % (key, j), ctx, int(c.get('span') or 12)))
            for j, c in enumerate(it.get('cols', [])))
        return '<div class="row%s">%s</div>' % (' row-btnmap' if is_btnmap(it) else '', cols)
    if t == 'text':
        return '<div class="b b-text%s"%s>%s</div>' % (fl, E(key + '.html'), rich(it.get('html')))
    if t == 'spacer':
        try: size = float(it.get('size') or 1)
        except (TypeError, ValueError): size = 1
        return '<div class="b b-spacer" style="--s:%g" aria-hidden="true"></div>' % max(0.5, min(round(size * 2) / 2, 40))
    if t == 'line':
        return '<hr class="b b-line">'
    if t == 'button' and photo_ok(it.get('image')):
        ext = ' target="_blank" rel="noopener"' if url(it.get('url')).startswith('http') else ''
        return '<a class="tile" href="%s"%s>%s<span class="tile-t"%s>%s</span><span class="tile-go" aria-hidden="true">&rarr;</span></a>' % (
            esc(url(it.get('url'))), ext, img_tag(it['image'], '', '(max-width: 640px) 100vw, 33vw', edit=key + '.image'), E(key + '.text'), esc(it.get('text')))
    if t == 'button':
        size = it.get('size') if it.get('size') in ('small', 'medium', 'large') else 'medium'
        align = it.get('align') if it.get('align') in ('left', 'center', 'right') else 'center'
        ext = ' target="_blank" rel="noopener"' if url(it.get('url')).startswith('http') else ''
        return '<div class="b b-button%s al-%s"><a class="btn btn-%s" href="%s"%s%s>%s</a></div>' % (
            fl, align, size, esc(url(it.get('url'))), ext, E(key + '.text'), esc(it.get('text')))
    if t == 'image':
        sizes = '(max-width: 640px) 100vw, %dvw' % max(10, round(100 * width / 12))
        extra = ''
        try: ratio = float(it.get('ratio') or 0)
        except (TypeError, ValueError): ratio = 0
        if 5 <= ratio <= 400:  # cropped to a fixed shape, like the old site did (height as % of width)
            try: fx, fy = [float(x) * 100 for x in str(it.get('focus') or '0.5,0.5').split(',')]
            except ValueError: fx = fy = 50
            extra = 'style="aspect-ratio:100/%g;object-fit:cover;object-position:%.0f%% %.0f%%"' % (ratio, fx, fy)
        im = img_tag(it.get('src'), it.get('alt'), sizes, edit=key + '.src', extra=extra)
        if not im: return ''
        if it.get('link'):
            ext = ' target="_blank" rel="noopener"' if url(it['link']).startswith('http') else ''
            im = '<a href="%s"%s>%s</a>' % (esc(url(it['link'])), ext, im)
        cap = '<figcaption%s>%s</figcaption>' % (E(key + '.caption'), rich(it['caption'])) if it.get('caption') else ''
        lay = it.get('layout') if it.get('layout') in ('stack', 'collage', 'poster', 'card', 'overlap') else 'inline'
        return '<figure class="b b-image lay-%s%s">%s%s</figure>' % (lay, fl, im, cap)
    if t == 'quote':
        src = '<figcaption%s>%s</figcaption>' % (E(key + '.source'), esc(it['source'])) if it.get('source') else ''
        return '<figure class="b b-quote"><blockquote%s>%s</blockquote>%s</figure>' % (E(key + '.html'), rich(it.get('html')), src)
    if t == 'map':
        try: z = max(1, min(int(it.get('zoom') or 12), 20))
        except (TypeError, ValueError): z = 12
        try: lat, lng = float(it['lat']), float(it['lng']); q = '%.6f,%.6f' % (lat, lng)
        except Exception:
            q = str(it.get('address') or '').strip()   # no coordinates: the map finds the street address
            if not q: return ''
        # no key needed for this embed; a plain Google map, like the old site
        src = 'https://maps.google.com/maps?q=%s&z=%d&output=embed' % (urllib.parse.quote(q, safe=','), z)
        link = 'https://www.google.com/maps/search/?api=1&query=%s' % urllib.parse.quote(q, safe='')
        h = max(250, min(int(it.get('size') or 12) * 35, 700))
        return ('<div class="b b-map"><iframe title="Map: %s" src="%s" style="height:%dpx" loading="lazy" referrerpolicy="no-referrer-when-downgrade"></iframe>'
                '<a class="map-link" href="%s" target="_blank" rel="noopener">View larger map</a></div>') % (esc(it.get('title') or 'location'), esc(src), h, esc(link))
    if t == 'form':
        return form_html(it, key, ctx)
    if t == 'countdown':
        until = str(it.get('until') or '')
        try: when = datetime.fromisoformat(until.replace('Z', '+00:00'))
        except ValueError: return ''
        if when.date() < TODAY: return ''   # over: show nothing rather than zeros
        return ('<div class="b b-countdown" data-until="%s"><p class="cd-title">%s</p><p class="cd-when"><time datetime="%s">%s</time></p>'
                '<div class="cd-units" aria-hidden="true"><span><b data-u="d">–</b>Days</span><span><b data-u="h">–</b>Hours</span><span><b data-u="m">–</b>Minutes</span></div></div>') % (
            esc(until), esc(it.get('title')), esc(until), when.strftime('%B %-d, %Y'))
    if t == 'stat':
        return '<div class="b b-stat"><p class="stat-n" data-count="%s">%s%s</p><p class="stat-l">%s</p></div>' % (
            esc(it.get('number')), esc(it.get('number')), esc(it.get('suffix')), esc(it.get('label')))
    if t == 'schools':
        return schools_html(it, ctx)
    if t == 'video':
        return video_html(it)
    if t == 'gallery':
        pics = [x for x in (it.get('images') or []) if photo_ok(x.get('src'))]
        if not pics: return ''
        cols = max(2, min(int(it.get('columns') or 3), 5))
        cells = ''.join('<figure><a href="%s" class="gal-a" data-caption="%s" aria-label="%s">%s</a>%s</figure>' % (
            esc(asset(photo_ok(x['src']))), esc(plain(x.get('caption')) or x.get('alt') or ''),
            esc('Open photo %d of %d%s' % (i + 1, len(pics), (': ' + x['alt']) if x.get('alt') else '')),
            img_tag(x['src'], x.get('alt'), '(max-width: 640px) 50vw, %dvw' % (100 // cols), edit='%s.images.%d.src' % (key, i),
                    lazy=not (ctx.get('sec_i', 9) <= 1 and i < cols)),   # the first row of a gallery near the top loads straight away
            '<figcaption>%s</figcaption>' % esc(plain(x['caption'])) if x.get('caption') else '') for i, x in enumerate(pics))
        return '<div class="b b-gallery" style="--cols:%d">%s</div>' % (cols, cells)
    if t in NEW_BLOCKS:
        return NEW_BLOCKS[t](it, key, ctx)
    if t == 'code':
        ctx['code'] = True
        h = str(it.get('html') or '')
        h = re.sub(r'(["\'(])uploads/', lambda m: m.group(1) + asset('uploads/'), h)
        return '<div class="b b-code">%s</div>' % h
    return ''

def form_html(it, key, ctx):
        ctx['forms'] += 1
        fid = 'f%d' % ctx['forms']
        rows = []
        steps = []
        seen, head, prev = set(), '', ''
        def help_for(f, fld):
            return ('<p class="ff-help" id="%s-h">%s</p>' % (fld, esc(f['help'])), ' aria-describedby="%s-h"' % fld) if f.get('help') else ('', '')
        for i, f in enumerate(it.get('fields') or []):
            typ = f.get('type'); lab = esc(f.get('label')); req = ' required aria-required="true"' if f.get('required') else ''
            star = ' <span class="req" aria-hidden="true">*</span>' if req else ''
            # every answer needs its own name in the email: repeat labels ("Please describe.") get the section or question before them
            base = str(f.get('label') or 'field%d' % i)
            nm = base
            if nm in seen: nm = '%s – %s' % (head, base) if head and '%s – %s' % (head, base) not in seen else '%s (%s)' % (base, prev[:60])
            if nm in seen: nm = '%s (%d)' % (base, i)
            if typ not in ('step', 'heading', 'note'): seen.add(nm); prev = base
            if typ == 'heading': head = base
            name = esc(nm)
            fld = '%s-%d' % (fid, i)
            hp, hd = help_for(f, fld)
            opts = [str(o) for o in (f.get('options') or []) if str(o).strip()][:60]
            if typ == 'step':
                steps.append((len(rows), f.get('label') or 'Step %d' % (len(steps) + 1)))
                continue
            if typ == 'heading':
                rows.append('<div class="ff-head"><h2>%s</h2>%s</div>' % (lab, rich(f.get('html'))))
                continue
            if typ == 'note':
                rows.append('<div class="ff-note">%s</div>' % rich(f.get('html')))
                continue
            if typ == 'radio' and opts:
                boxes = ''.join('<label class="ff-check"><input type="radio" name="%s" value="%s"%s> %s</label>' % (name, esc(x), req if j == 0 else '', esc(x)) for j, x in enumerate(opts))
                rows.append('<fieldset class="ff ff-checks ff-radio"%s><legend>%s%s</legend>%s%s</fieldset>' % (hd, lab, star, hp, boxes))
                continue
            if typ == 'address':
                parts = (('street', 'Street address', 'street-address'), ('city', 'City', 'address-level2'), ('region', 'State / Province / Region', 'address-level1'),
                         ('postal', 'ZIP / Postal code', 'postal-code'), ('country', 'Country', 'country-name'))
                inner = ''.join('<label><span>%s</span><input name="%s (%s)" data-label="%s" autocomplete="%s" maxlength="200"%s></label>' % (
                    pl, name, k, pl.lower(), ac, req if k in ('street', 'city', 'country') else '') for k, pl, ac in parts)
                rows.append('<fieldset class="ff ff-addr"><legend>%s%s</legend>%s%s</fieldset>' % (lab, star, hp, inner))
                continue
            if typ == 'name':
                rows.append('<fieldset class="ff ff-name"><legend>%s%s</legend><label><span>First name</span><input name="%s (first)" data-label="first name" autocomplete="given-name" maxlength="200"%s></label>'
                            '<label><span>Last name</span><input name="%s (last)" data-label="last name" autocomplete="family-name" maxlength="200"%s></label></fieldset>' % (lab, star, name, req, name, req))
            elif typ == 'textarea':
                rows.append('<div class="ff"><label for="%s">%s%s</label>%s<textarea id="%s" name="%s" data-label="%s" rows="5" maxlength="5000"%s%s></textarea></div>' % (fld, lab, star, hp, fld, name, lab, req, hd))
            elif typ == 'select' and opts:
                o = '<option value="">Choose…</option>' + ''.join('<option>%s</option>' % esc(x) for x in opts)
                rows.append('<div class="ff"><label for="%s">%s%s</label>%s<select id="%s" name="%s" data-label="%s"%s%s>%s</select></div>' % (fld, lab, star, hp, fld, name, lab, req, hd, o))
            elif typ == 'checkboxes' and opts:
                boxes = ''.join('<label class="ff-check"><input type="checkbox" name="%s" value="%s"> %s</label>' % (name, esc(x), esc(x)) for x in opts)
                rows.append('<fieldset class="ff ff-checks"%s><legend>%s%s</legend>%s%s</fieldset>' % (hd, lab, star, hp, boxes))
            else:
                kind = {'email': 'email', 'phone': 'tel', 'date': 'date', 'number': 'number'}.get(typ, 'text')
                ac = {'email': ' autocomplete="email"', 'phone': ' autocomplete="tel"'}.get(typ, '')
                rows.append('<div class="ff"><label for="%s">%s%s</label>%s<input id="%s" type="%s" name="%s" data-label="%s" maxlength="500"%s%s%s></div>' % (fld, lab, star, hp, fld, kind, name, lab, ac, req, hd))
        if steps:
            # a long application in steps: each step is a fieldset; site.js shows one at a time (all show without JavaScript)
            cuts = [k for k, _ in steps] + [len(rows)]
            body = ''.join('<fieldset class="step" data-step="%d"><legend class="step-t">%s</legend>%s</fieldset>' % (n + 1, esc(lbl), ''.join(rows[cuts[n]:cuts[n + 1]]))
                           for n, (_, lbl) in enumerate(steps))
            body = ''.join(rows[:cuts[0]]) + body
            nav = '<ol class="steps-nav" aria-hidden="true">%s</ol>' % ''.join('<li>%s</li>' % esc(lbl) for _, lbl in steps)
        else:
            body, nav = ''.join(rows), ''
        ts = ''
        if ctx.get('turnstile'):
            ctx['uses_turnstile'] = True
            ts = '<div class="cf-turnstile" data-sitekey="%s" data-size="flexible" data-theme="light"></div>' % esc(ctx['turnstile'])
        privacy = it.get('privacy') or 'We use what you send only to answer you. It is emailed to our team and not stored on this website.'
        return ('<form class="b b-form%s" id="%s" data-form="%s" data-thanks="%s" novalidate>%s'
                '<p class="form-note">Fields marked <span class="req">*</span> are required.</p>%s'
                '<label class="hp" aria-hidden="true">Website<input name="website" tabindex="-1" autocomplete="off"></label>%s'
                '<div class="form-go"><button type="submit" class="btn"%s>%s</button></div><p class="form-msg" role="status" aria-live="polite"></p>'
                '<p class="form-privacy">%s</p></form>') % (
            ' form-steps' if steps else '', fid, esc(it.get('name') or 'Contact form'), esc(plain(it.get('thanks')) or 'Thank you!'), nav, body, ts,
            E(key + '.button') if key else '', esc(it.get('button') or 'Submit'), esc(privacy))

# ---------------------------------------------------------------- story blocks (the 2026 redesign)
# Each block is plain JSON that the admin can edit. Text fields are escaped (esc) or checked rich text (rich); links go
# through url(); photos through img_tag(). Every interactive block works as plain content without JavaScript: site.js
# only adds the behaviour (slides, filters, the quiz, saved checklists, the step-by-step journey).
def _focus(v):
    try: fx, fy = [float(x) * 100 for x in str(v or '0.5,0.5').split(',')]
    except ValueError: fx = fy = 50
    return 'style="object-position:%.0f%% %.0f%%"' % (fx, fy)

def _ext(u): return ' target="_blank" rel="noopener"' if u.startswith('http') else ''

def btn_row(lst, key, cls=''):
    """[{text, url, style: primary|ghost|light|link}] -> a row of buttons. The first is the primary one unless a style is given."""
    out = []
    for i, b in enumerate(lst or []):
        if not isinstance(b, dict) or not b.get('text') or not url(b.get('url')): continue
        u = url(b['url'])
        style = b.get('style') if b.get('style') in ('primary', 'ghost', 'light', 'link') else ('primary' if not out else 'ghost')
        out.append('<a class="btn btn-%s" href="%s"%s%s>%s%s</a>' % (style, esc(u), _ext(u), E('%s.%d.text' % (key, i)) if key else '', esc(b['text']),
                   ' <span aria-hidden="true">&rarr;</span>' if style == 'link' else ''))
    return '<div class="btns%s">%s</div>' % (cls, ''.join(out)) if out else ''

def _lines(title, key):
    """A display title; each line (split on a new line) rises into view on its own (see .motion .ln)."""
    ls = [x for x in str(title or '').split('\n') if x.strip()]
    return ''.join('<span class="ln"><span style="--i:%d">%s</span></span>' % (i, esc(x)) for i, x in enumerate(ls))

def b_hero(it, key, ctx):
    """Full-screen opening: up to 6 photos that cross-fade (with a pause button), the headline, a line under it and buttons."""
    slides = [x for x in it.get('slides') or [] if isinstance(x, dict) and photo_ok(x.get('src'))][:6]
    def slide(i, x):
        im = img_tag(x['src'], '', '100vw', '', '%s.slides.%d.src' % (key, i), lazy=i > 0, extra=_focus(x.get('focus')))
        if i:   # later photos load only after the page has finished loading (site.js), so the first one arrives sooner
            im = im.replace(' src="', ' data-src="', 1).replace(' srcset="', ' data-srcset="', 1).replace(' loading="lazy"', '', 1)
        return '<div class="hero-slide%s">%s</div>' % (' on' if i == 0 else '', im)
    media = ''.join(slide(i, x) for i, x in enumerate(slides))
    ctl = ('<button type="button" class="hero-pause" aria-pressed="false" hidden><span class="sr">Pause the photos</span></button>'
           if len(slides) > 1 else '')
    cue = '<a class="hero-cue" href="#%s"><span>%s</span></a>' % (esc(it.get('cue_to') or 'start'), esc(it.get('cue') or 'Scroll')) if it.get('cue', 'Scroll') else ''
    return ('<div class="hero%s"><div class="hero-media" aria-hidden="true">%s</div><div class="hero-in">'
            '%s<h1 class="hero-t"%s>%s</h1>%s%s</div>%s%s</div>') % (
        ' hero-short' if it.get('short') else '', media,
        '<p class="kicker hero-k"%s>%s</p>' % (E(key + '.kicker'), esc(it['kicker'])) if it.get('kicker') else '',
        '', _lines(it.get('title'), key),
        '<p class="hero-lead"%s>%s</p>' % (E(key + '.text'), esc(it['text'])) if it.get('text') else '',
        btn_row(it.get('buttons'), key + '.buttons', ' hero-btns'), ctl, cue)

def b_chapter(it, key, ctx):
    """A chapter opening: a large number, a small label, the heading and a short paragraph."""
    al = ' chap-c' if it.get('align') == 'center' else ''
    return '<header class="b chap%s">%s<div class="chap-in">%s<h2 class="chap-t"%s>%s</h2>%s</div></header>' % (
        al, '<span class="chap-n" aria-hidden="true">%s</span>' % esc(it['n']) if it.get('n') else '',
        '<p class="kicker"%s>%s</p>' % (E(key + '.kicker'), esc(it['kicker'])) if it.get('kicker') else '',
        E(key + '.title'), esc(it.get('title')),
        '<div class="chap-text"%s>%s</div>' % (E(key + '.html'), rich(it['html'])) if it.get('html') else '')

def _card_img(x, key, sizes):
    return img_tag(x.get('image'), x.get('alt') or '', sizes, edit=key + '.image', extra=_focus(x.get('focus')))

def b_bento(it, key, ctx):
    """A grid of tiles of different sizes (l = large, w = wide, t = tall, s = small). A tile with a photo shows it behind
    its words; one without a photo takes a colour (tone). Each tile can link somewhere."""
    cells = []
    for i, x in enumerate(it.get('items') or []):
        k = '%s.items.%d' % (key, i)
        size = x.get('size') if x.get('size') in ('l', 'w', 't', 's') else 's'
        tone = x.get('tone') if x.get('tone') in TONES else ''
        im = _card_img(x, k, '(max-width: 760px) 100vw, %s' % ('66vw' if size in ('l', 'w') else '33vw'))
        u = url(x.get('url'))
        facts = ''.join('<li>%s</li>' % esc(f) for f in x.get('facts') or [] if f)
        inner = '%s<div class="bt-in">%s<h3 class="bt-t"%s>%s</h3>%s%s%s</div>' % (
            im, '<p class="bt-k"%s>%s</p>' % (E(k + '.kicker'), esc(x['kicker'])) if x.get('kicker') else '',
            E(k + '.title'), esc(x.get('title')), '<p class="bt-x"%s>%s</p>' % (E(k + '.text'), esc(x['text'])) if x.get('text') else '',
            '<ul class="bt-f">%s</ul>' % facts if facts else '', '<span class="bt-go" aria-hidden="true">&rarr;</span>' if u else '')
        cls = 'bt bt-%s%s%s' % (size, ' bt-img' if im else '', ' tone-' + tone if tone and not im else '')
        cells.append('<a class="%s tilt" href="%s"%s>%s</a>' % (cls, esc(u), _ext(u), inner) if u else '<div class="%s">%s</div>' % (cls, inner))
    return '<div class="b bento">%s</div>' % ''.join(cells) if cells else ''

def b_journey(it, key, ctx):
    """Steps told one after another. On wide screens a photo panel stays in view and changes with the step being read;
    a line along the steps fills in as the reader goes. Every step is ordinary content, so it reads well anywhere."""
    steps = [x for x in it.get('steps') or [] if isinstance(x, dict) and x.get('title')]
    if not steps: return ''
    pics, lis, last = [], [], ''
    for i, x in enumerate(steps):
        k = '%s.steps.%d' % (key, i)
        src = photo_ok(x.get('image')) or last
        if photo_ok(x.get('image')): last = src
        im = img_tag(src, x.get('alt') or '', '(max-width: 900px) 100vw, 45vw', edit=k + '.image', extra=_focus(x.get('focus'))) if src else ''
        pics.append('<div class="jr-pic%s" data-i="%d">%s</div>' % (' on' if i == 0 else '', i, im))
        lis.append('<li class="jr-step" data-i="%d"><span class="jr-n" aria-hidden="true">%02d</span><div class="jr-body">%s<h3 class="jr-t"%s>%s</h3>'
                   '<div class="jr-x"%s>%s</div>%s</div>%s</li>' % (
            i, i + 1, '<p class="jr-k">%s</p>' % esc(x['kicker']) if x.get('kicker') else '', E(k + '.title'), esc(x['title']),
            E(k + '.html'), rich(x.get('html')), btn_row(x.get('buttons'), k + '.buttons'), '<div class="jr-m">%s</div>' % im if im else ''))
    return ('<div class="b journey"><div class="jr-media" aria-hidden="true">%s</div><ol class="jr-steps" aria-label="%s">%s</ol></div>') % (
        ''.join(pics), esc(it.get('label') or 'Steps'), ''.join(lis))

def b_hscroll(it, key, ctx):
    """A row of cards that scrolls sideways (swipe, trackpad, keyboard or the arrow buttons)."""
    cards = []
    for i, x in enumerate(it.get('items') or []):
        k = '%s.items.%d' % (key, i)
        u = url(x.get('url'))
        body = '%s<div class="hs-in">%s<h3 class="hs-t"%s>%s</h3>%s</div>' % (
            _card_img(x, k, '(max-width: 760px) 80vw, 30vw'), '<p class="bt-k">%s</p>' % esc(x['kicker']) if x.get('kicker') else '',
            E(k + '.title'), esc(x.get('title')), '<p%s>%s</p>' % (E(k + '.text'), esc(x['text'])) if x.get('text') else '')
        cards.append('<li class="hs-card%s">%s</li>' % (' hs-noimg' if not photo_ok(x.get('image')) else '',
                     '<a href="%s"%s>%s</a>' % (esc(u), _ext(u), body) if u else body))
    if not cards: return ''
    lab = esc(it.get('label') or 'More')
    return ('<div class="b hs"><div class="hs-ctl" hidden><button type="button" class="hs-prev" aria-label="Scroll back">&larr;</button>'
            '<button type="button" class="hs-next" aria-label="Scroll on">&rarr;</button></div>'
            '<ul class="hs-track" role="list" aria-label="%s" tabindex="0">%s</ul></div>') % (lab, ''.join(cards))

def b_faq(it, key, ctx):
    """Questions and answers that open and close (no JavaScript needed). They are also given to search engines as an FAQ."""
    out = []
    for i, x in enumerate(it.get('items') or []):
        if not x.get('q') or not x.get('html'): continue
        k = '%s.items.%d' % (key, i)
        ctx.setdefault('faq', []).append((plain(x['q']), re.sub(r'\s+', ' ', plain(rich(x['html']))).strip()))
        out.append('<details class="faq-i"><summary%s>%s</summary><div class="faq-a"%s>%s</div></details>' % (E(k + '.q'), esc(x['q']), E(k + '.html'), rich(x['html'])))
    return '<div class="b faq">%s</div>' % ''.join(out) if out else ''

def b_finder(it, key, ctx):
    """Cards with filter buttons above them (e.g. by length or who it is for). Without JavaScript every card simply shows."""
    filters = [f for f in it.get('filters') or [] if f.get('key') and f.get('options')]
    cards = []
    for i, x in enumerate(it.get('items') or []):
        k = '%s.items.%d' % (key, i)
        tags = {f['key']: [str(v) for v in (x.get('tags') or {}).get(f['key']) or []] for f in filters}
        u = url(x.get('url'))
        facts = ''.join('<li>%s</li>' % esc(f) for f in x.get('facts') or [] if f)
        chips = ''.join('<span class="chip">%s</span>' % esc(v) for f in filters for v in tags[f['key']])
        cards.append(('<article class="fd-card" data-tags="%s">%s<div class="fd-in">%s<h3 class="fd-t"%s>%s</h3>%s%s<div class="chips">%s</div>%s</div></article>') % (
            esc(json.dumps(tags)), _card_img(x, k, '(max-width: 640px) 100vw, (max-width: 1040px) 50vw, 33vw'),
            '<p class="bt-k">%s</p>' % esc(x['kicker']) if x.get('kicker') else '',
            E(k + '.title'), '<a href="%s"%s>%s</a>' % (esc(u), _ext(u), esc(x.get('title'))) if u else esc(x.get('title')),
            '<p class="fd-x"%s>%s</p>' % (E(k + '.text'), esc(x['text'])) if x.get('text') else '', '<ul class="fd-f">%s</ul>' % facts if facts else '', chips,
            '<span class="fd-go" aria-hidden="true">%s &rarr;</span>' % esc(x.get('more') or 'Learn more') if u else ''))
    if not cards: return ''
    groups = ''.join('<div class="fd-g" role="group" aria-label="%s"><span class="fd-l" aria-hidden="true">%s</span><button type="button" class="chipbtn" data-k="%s" data-v="" aria-pressed="true">All</button>%s</div>' % (
        esc(f.get('label') or f['key']), esc(f.get('label') or f['key']), esc(f['key']),
        ''.join('<button type="button" class="chipbtn" data-k="%s" data-v="%s" aria-pressed="false">%s</button>' % (esc(f['key']), esc(o), esc(o)) for o in f['options']))
        for f in filters)
    return ('<div class="b finder"><div class="fd-filters" hidden>%s</div><p class="fd-count" role="status" aria-live="polite"></p>'
            '<div class="fd-grid">%s</div><p class="fd-empty" hidden>%s</p></div>') % (
        groups, ''.join(cards), esc(it.get('empty') or 'Nothing matches all of those. Try fewer filters.'))

def b_quiz(it, key, ctx):
    """A short set of questions; each answer points toward one or more of the results. site.js shows the best matches.
    Without JavaScript the questions are hidden and every result is listed."""
    results = [r for r in it.get('results') or [] if r.get('id') and r.get('title')]
    ids = {r['id'] for r in results}
    qs = []
    for i, q in enumerate(it.get('questions') or []):
        opts = ''.join('<label class="qz-o"><input type="radio" name="qz%d" value="%s"> <span>%s</span></label>' % (
            i, esc(' '.join(x for x in o.get('add') or [] if x in ids)), esc(o.get('label'))) for o in q.get('options') or [] if o.get('label'))
        qs.append('<fieldset class="qz-q" data-q="%d"><legend><span class="qz-n">%d / %d</span>%s</legend><div class="qz-os">%s</div></fieldset>' % (
            i, i + 1, len(it.get('questions') or []), esc(q.get('q')), opts))
    res = []
    for j, r in enumerate(results):
        k = '%s.results.%d' % (key, j)
        u = url(r.get('url'))
        res.append('<article class="qz-r" data-id="%s">%s<div class="qz-ri"><h3%s>%s</h3><p%s>%s</p>%s</div></article>' % (
            esc(r['id']), _card_img(r, k, '(max-width: 640px) 100vw, 30vw'), E(k + '.title'), esc(r['title']), E(k + '.text'), esc(r.get('text')),
            '<a class="btn btn-small" href="%s"%s>%s</a>' % (esc(u), _ext(u), esc(r.get('button') or 'Learn more')) if u else ''))
    return ('<div class="b quiz"><form class="qz-form" hidden>%s<div class="qz-go"><button type="submit" class="btn">%s</button>'
            '<button type="reset" class="btn btn-ghost">Start again</button></div></form>'
            '<div class="qz-out" tabindex="-1"><h3 class="qz-h">%s</h3><div class="qz-rs">%s</div></div><p class="qz-note"%s>%s</p></div>') % (
        ''.join(qs), esc(it.get('button') or 'Show my matches'), esc(it.get('all_heading') or 'Every way to get involved'),
        ''.join(res), E(key + '.note'), esc(it.get('note') or ''))

def b_checklist(it, key, ctx):
    """Tick-boxes that this browser remembers (nothing is sent anywhere)."""
    items = [x for x in it.get('items') or [] if str(x).strip()]
    if not items: return ''
    cid = re.sub(r'[^a-z0-9-]', '', str(it.get('id') or 'list').lower())[:30] or 'list'
    lis = ''.join('<li><label class="ck-i"><input type="checkbox" data-n="%d"> <span>%s</span></label></li>' % (i, esc(x)) for i, x in enumerate(items))
    return ('<div class="b checklist" data-ck="%s">%s<div class="ck-bar" aria-hidden="true"><span></span></div><p class="ck-count" aria-live="polite"></p>'
            '<ul class="ck">%s</ul><p class="ck-note">Your ticks are saved only in this browser.</p></div>') % (
        cid, '<h3%s>%s</h3>' % (E(key + '.title'), esc(it['title'])) if it.get('title') else '', lis)

def b_feature(it, key, ctx):
    """A photo and words side by side, the photo a little larger and offset (flip puts the photo on the right)."""
    im = img_tag(it.get('image'), it.get('alt') or '', '(max-width: 860px) 100vw, 55vw', edit=key + '.image', extra=_focus(it.get('focus')))
    facts = ''.join('<div><dt>%s</dt><dd>%s</dd></div>' % (esc(f.get('label')), esc(f.get('value'))) for f in it.get('facts') or [] if f.get('label'))
    return ('<div class="b feature%s">%s<div class="ft-in">%s<h2 class="ft-t"%s>%s</h2><div class="ft-x"%s>%s</div>%s%s</div></div>') % (
        ' ft-flip' if it.get('flip') else '', '<figure class="ft-img tilt">%s</figure>' % im if im else '',
        '<p class="kicker"%s>%s</p>' % (E(key + '.kicker'), esc(it['kicker'])) if it.get('kicker') else '',
        E(key + '.title'), esc(it.get('title')), E(key + '.html'), rich(it.get('html')),
        '<dl class="facts">%s</dl>' % facts if facts else '', btn_row(it.get('buttons'), key + '.buttons'))

def b_facts(it, key, ctx):
    """Key facts as a row of labelled values (length, dates, cost …)."""
    cells = ''.join('<div><dt>%s</dt><dd>%s</dd></div>' % (esc(f.get('label')), esc(f.get('value'))) for f in it.get('items') or [] if f.get('label'))
    return '<dl class="b facts facts-row">%s</dl>' % cells if cells else ''

def b_steps(it, key, ctx):
    """Numbered steps in a row (how to apply, how a team visit works)."""
    lis = ''.join('<li><h3%s>%s</h3><div%s>%s</div></li>' % (E('%s.items.%d.title' % (key, i)), esc(x.get('title')), E('%s.items.%d.html' % (key, i)), rich(x.get('html')))
                  for i, x in enumerate(it.get('items') or []) if x.get('title'))
    return '<ol class="b stepsb">%s</ol>' % lis if lis else ''

def b_cta(it, key, ctx):
    """A closing call to action, over a photo if one is given."""
    im = img_tag(it.get('image'), '', '100vw', 'cta-bg', key + '.image', extra=_focus(it.get('focus')))
    return '<div class="b ctab%s">%s<div class="ctab-in"><h2 class="ctab-t"%s>%s</h2>%s%s</div></div>' % (
        ' ctab-img' if im else '', im, E(key + '.title'), _lines(it.get('title'), key),
        '<p class="ctab-x"%s>%s</p>' % (E(key + '.text'), esc(it['text'])) if it.get('text') else '', btn_row(it.get('buttons'), key + '.buttons'))

def b_posts(it, key, ctx):
    """The newest blog posts as a magazine spread (the first large)."""
    posts = sorted(ctx.get('auto_posts') or [], key=lambda p: p.get('date') or '', reverse=True)[:max(1, min(int(it.get('count') or 3), 6))]
    out = []
    for i, p in enumerate(posts):
        im = img_tag(p.get('image'), '', '(max-width: 760px) 100vw, %s' % ('60vw' if i == 0 else '30vw'))
        out.append('<article class="mg-i%s">%s<div class="mg-in">%s<h3><a href="%s">%s</a></h3><p>%s</p><span class="more" aria-hidden="true">Read the story <span>&rarr;</span></span></div></article>' % (
            ' mg-lead' if i == 0 else '', '<div class="mg-img">%s</div>' % im if im else '',
            '<p class="card-date"><time datetime="%s">%s</time></p>' % (esc(p['date']), fmt_date(p['date'])) if p.get('date') else '',
            esc(url(p['url'])), esc(p['title']), esc(plain(p.get('excerpt')))))
    return '<div class="b mag">%s</div>' % ''.join(out) if out else ''

def b_split(it, key, ctx):
    """A short list of points, each with a photo (the About page's "Why YWAM Santa Cruz?")."""
    cells = []
    for i, x in enumerate(it.get('items') or []):
        k = '%s.items.%d' % (key, i)
        cells.append('<article class="pt">%s<h3%s>%s</h3><p%s>%s</p></article>' % (
            '<div class="pt-img">%s</div>' % _card_img(x, k, '(max-width: 640px) 100vw, 25vw') if photo_ok(x.get('image')) else '',
            E(k + '.title'), esc(x.get('title')), E(k + '.text'), esc(x.get('text'))))
    return '<div class="b points">%s</div>' % ''.join(cells) if cells else ''

NEW_BLOCKS = {'hero': b_hero, 'chapter': b_chapter, 'bento': b_bento, 'journey': b_journey, 'hscroll': b_hscroll, 'faq': b_faq,
              'finder': b_finder, 'quiz': b_quiz, 'checklist': b_checklist, 'feature': b_feature, 'facts': b_facts, 'steps': b_steps,
              'cta': b_cta, 'posts': b_posts, 'points': b_split}

# ---------------------------------------------------------------- schools (content/schools.json)
SCHOOLS = {'schools': []}
def _d(v):
    try: return date.fromisoformat(str(v)[:10])
    except ValueError: return None
def fmt_date(v):
    d = _d(v)
    return d.strftime('%B %-d, %Y') if d else esc(v)
def upcoming(school):
    """Sessions that haven't finished yet, soonest first. A session without an end date stays until its start date passes."""
    out = []
    for se in school.get('sessions') or []:
        end = _d(se.get('end')) or _d(se.get('start'))
        if se.get('hidden') or (end and end < TODAY): continue
        out.append(se)
    return sorted(out, key=lambda x: str(x.get('start') or '9999'))

def session_html(sc, se):
    rows = []
    when = fmt_date(se.get('start'))
    if se.get('end'): when += ' – ' + fmt_date(se.get('end'))
    for label, k in (('Lecture phase', 'lecture'), ('Outreach', 'outreach'), ('Apply by', 'deadline')):
        if se.get(k): rows.append('<dt>%s</dt><dd>%s</dd>' % (label, fmt_date(se[k]) if _d(se[k]) and len(str(se[k])) == 10 else esc(se[k])))
    for label, k in (('Lecture cost', 'lecture_cost'), ('Outreach cost', 'outreach_cost'), ('Cost', 'cost'), ('Application fee', 'application_fee')):
        if se.get(k): rows.append('<dt>%s</dt><dd>%s</dd>' % (label, esc(se[k])))
    status = se.get('status') if se.get('status') in ('open', 'full', 'waitlist', 'closed', 'soon') else ''
    badge = {'open': 'Applications open', 'full': 'Full', 'waitlist': 'Waitlist', 'closed': 'Applications closed', 'soon': 'Opening soon'}.get(status, '')
    apply = se.get('apply_url') or sc.get('apply_url')
    btn = '<a class="btn btn-small" href="%s"%s>Apply now<span class="sr"> to %s %s</span></a>' % (
        esc(url(apply)), ' target="_blank" rel="noopener"' if url(apply).startswith('http') else '', esc(sc.get('short') or sc.get('name')), esc(se.get('label') or ''))\
        if apply and status not in ('full', 'closed') else ''
    return ('<div class="session">%s<p class="when">%s%s</p><dl>%s</dl>%s%s</div>' % (
        '<span class="badge badge-%s">%s</span>' % (status, badge) if badge else '',
        '<strong>%s</strong><br>' % esc(se['label']) if se.get('label') else '', when, ''.join(rows),
        '<p class="note">%s</p>' % rich(se['note']) if se.get('note') else '', btn))

def schools_html(it, ctx):
    """{t: schools, show: cards|dates, only: [ids]}: program cards (training overview) or the date and price table of
    the given schools (a school's own page). Everything comes from content/schools.json, edited under Admin → Schools."""
    only = it.get('only') or []
    lst = [sc for sc in SCHOOLS.get('schools') or [] if not sc.get('hidden') and (not only or sc.get('id') in only)]
    if not lst: return ''
    if it.get('show') == 'dates':
        out = []
        for sc in lst:
            ups = upcoming(sc)
            body = ''.join(session_html(sc, se) for se in ups) or '<p class="none">%s</p>' % esc(
                sc.get('no_dates_text') or SCHOOLS.get('no_dates_text') or 'New dates are coming soon. Contact us to hear when applications open.')
            out.append('<section class="b b-dates" aria-label="%s dates and costs"><h3>%s</h3><div class="sessions">%s</div>%s</section>' % (
                esc(sc.get('name')), esc(it.get('heading') or 'Upcoming dates & costs'), body,
                '<p class="price-note">%s</p>' % rich(SCHOOLS['price_note']) if SCHOOLS.get('price_note') else ''))
        return ''.join(out)
    cards = []
    for sc in lst:
        ups = upcoming(sc)
        nxt = ('Next start: %s' % fmt_date(ups[0].get('start'))) if ups and ups[0].get('start') else 'Dates coming soon'
        im = img_tag(sc.get('image'), sc.get('image_alt') or sc.get('name'), '(max-width: 640px) 100vw, (max-width: 1024px) 50vw, 33vw')
        page = url(sc.get('page')) or '#'
        cards.append('<article class="prog">%s<div class="prog-in"><p class="prog-kicker">%s%s</p><h3><a href="%s">%s</a></h3>'
                     '<p>%s</p><p class="prog-next">%s</p><a class="more" href="%s" aria-hidden="true" tabindex="-1">Learn more <span aria-hidden="true">&rarr;</span></a></div></article>' % (
            '<a class="prog-img" href="%s" tabindex="-1" aria-hidden="true">%s</a>' % (esc(page), im) if im else '',
            esc(sc.get('short') or ''), (' · ' + esc(sc['length'])) if sc.get('length') else '', esc(page), esc(sc.get('name')),
            esc(sc.get('summary') or ''), nxt, esc(page)))
    return '<div class="b b-progs">%s</div>' % ''.join(cards)

def video_html(it):
    """YouTube: a light preview that loads the real player (youtube-nocookie.com) only when pressed. Vimeo: a lazy player."""
    vid = re.sub(r'[^A-Za-z0-9_-]', '', str(it.get('id') or ''))[:20]
    title = esc(it.get('title') or 'Video')
    if not vid: return ''
    if it.get('provider') == 'vimeo':
        return ('<div class="b b-video"><iframe src="https://player.vimeo.com/video/%s?dnt=1" title="%s" loading="lazy" '
                'allow="fullscreen; picture-in-picture" allowfullscreen></iframe></div>') % (vid, title)
    return ('<div class="b b-video"><button type="button" class="yt" data-yt="%s" aria-label="Play video: %s">'
            '<img src="https://i.ytimg.com/vi/%s/hqdefault.jpg" alt="" loading="lazy" decoding="async" width="480" height="360">'
            '<span class="yt-play" aria-hidden="true"></span></button></div>') % (vid, title, vid)

# ---------------------------------------------------------------- page shell
# Fonts are served from this site (assets/fonts/, see assets/fonts.css): no Google Fonts request, nothing to block in the CSP.
FONT_PRELOAD = ('assets/fonts/display.woff2', 'assets/fonts/sans.woff2')
def nav_html(st, cls):
    """The main menu. A folder opens a panel ("mega menu") of its links, each with an optional one-line description,
    and, on wide screens, an optional photo and introduction that link to the folder's own page."""
    out = []
    for i, n in enumerate(st.get('nav') or []):
        if n.get('items'):
            sub = ''.join('<a href="%s"><span class="mm-l"%s>%s</span>%s</a>' % (
                esc(url(x.get('url'))), E('settings.json|nav.%d.items.%d.label' % (i, j)), esc(x.get('label')),
                '<span class="mm-d"%s>%s</span>' % (E('settings.json|nav.%d.items.%d.desc' % (i, j)), esc(x['desc'])) if x.get('desc') else '')
                for j, x in enumerate(n['items']))
            feat = ''
            if cls == 'nav' and (n.get('intro') or photo_ok(n.get('image'))):
                u = url(n.get('url')) or url(n['items'][0].get('url'))
                feat = '<a class="mm-feat" href="%s" tabindex="-1">%s<span class="mm-fi"><span class="mm-fl">%s</span>%s</span></a>' % (
                    esc(u), img_tag(n.get('image'), '', '320px'), esc(n.get('label')),
                    '<span class="mm-fx">%s</span>' % esc(n['intro']) if n.get('intro') else '')
            out.append('<div class="nav-folder"><button type="button" class="nav-item" aria-expanded="false"%s>%s</button><div class="nav-sub%s"><div class="mm-links">%s</div>%s</div></div>'
                       % (E('settings.json|nav.%d.label' % i), esc(n.get('label')), ' mega' if feat else '', sub, feat))
        else:
            out.append('<a class="nav-item" href="%s"%s>%s</a>' % (esc(url(n.get('url'))), E('settings.json|nav.%d.label' % i), esc(n.get('label'))))
    return '<nav class="%s" aria-label="Main">%s</nav>' % (cls, ''.join(out))

def service_url(st):
    """The admin sign-in service also receives the contact forms. Its address is set once in admin/index.html."""
    if st.get('form_service'): return st['form_service'].strip().rstrip('/')
    try:
        m = re.search(r'<meta name="admin-service" content="([^"]*)"', open(os.path.join(ROOT, 'admin', 'index.html'), encoding='utf-8').read())
        v = (m.group(1) if m else '').strip().rstrip('/')
        return v if v.startswith('https://') else ''
    except OSError:
        return ''

def csp(st, ctx):
    has_code = ctx.get('code')
    script = ["'self'", 'https://static.cloudflareinsights.com', 'https://www.googletagmanager.com']
    frame = ['https://maps.google.com', 'https://www.google.com', 'https://connect.clickandpledge.com', 'https://www.youtube-nocookie.com',
             'https://www.youtube.com', 'https://player.vimeo.com']
    if ctx.get('uses_turnstile'):
        script.append('https://challenges.cloudflare.com'); frame.append('https://challenges.cloudflare.com')
    if has_code: script += ["'unsafe-inline'", 'https://resources.connect.clickandpledge.com', 'https://connect.clickandpledge.com']
    return '; '.join([
        "default-src 'self'",
        'script-src ' + ' '.join(script),
        "style-src 'self' 'unsafe-inline'",
        "font-src 'self'",
        "img-src 'self' data: https://i.ytimg.com https://*.google-analytics.com https://*.googletagmanager.com",
        'frame-src ' + ' '.join(frame),
        "connect-src 'self' %s https://cloudflareinsights.com https://*.google-analytics.com https://*.analytics.google.com",
        "form-action 'self' https://connect.clickandpledge.com",
        "base-uri 'self'",
        "object-src 'none'",
        "upgrade-insecure-requests",
    ]).replace('%s', service_url(st) or 'https://*.workers.dev')

SOCIAL_ICONS = {
    'facebook': '<path d="M14 8h3V4h-3c-2.8 0-4.5 1.8-4.5 4.6V11H7v4h2.5v9h4v-9h3l.5-4h-3.5V8.8c0-.5.3-.8.5-.8z"/>',
    'instagram': '<path d="M12 7.3a4.7 4.7 0 1 0 0 9.4 4.7 4.7 0 0 0 0-9.4zm0 7.7a3 3 0 1 1 0-6 3 3 0 0 1 0 6zm6-7.9a1.1 1.1 0 1 1-2.2 0 1.1 1.1 0 0 1 2.2 0zM21.9 7c-.1-1.6-.4-3-1.6-4.2S17.6 1.2 16 1.1C14.4 1 9.6 1 8 1.1 6.4 1.2 5 1.5 3.8 2.7S2.2 5.4 2.1 7C2 8.6 2 13.4 2.1 15c.1 1.6.4 3 1.6 4.2s2.6 1.5 4.2 1.6c1.6.1 6.4.1 8 0 1.6-.1 3-.4 4.2-1.6s1.5-2.6 1.6-4.2c.1-1.6.1-6.4.2-8zM19.8 18a3.4 3.4 0 0 1-1.9 1.9c-1.3.5-4.4.4-5.9.4s-4.6.1-5.9-.4A3.4 3.4 0 0 1 4.2 18c-.5-1.3-.4-4.4-.4-5.9s-.1-4.6.4-5.9A3.4 3.4 0 0 1 6.1 4.3c1.3-.5 4.4-.4 5.9-.4s4.6-.1 5.9.4a3.4 3.4 0 0 1 1.9 1.9c.5 1.3.4 4.4.4 5.9s.1 4.6-.4 5.9z"/>',
    'youtube': '<path d="M23 7.2a3 3 0 0 0-2.1-2.1C19 4.6 12 4.6 12 4.6s-7 0-8.9.5A3 3 0 0 0 1 7.2 31 31 0 0 0 .5 12a31 31 0 0 0 .5 4.8 3 3 0 0 0 2.1 2.1c1.9.5 8.9.5 8.9.5s7 0 8.9-.5a3 3 0 0 0 2.1-2.1 31 31 0 0 0 .5-4.8 31 31 0 0 0-.5-4.8zM9.7 15V9l5.8 3-5.8 3z"/>',
    'vimeo': '<path d="M22 7.4c-.1 2-1.5 4.7-4.2 8.1-2.8 3.6-5.1 5.4-7 5.4-1.2 0-2.2-1.1-3-3.3L6.2 11.5C5.6 9.3 5 8.2 4.3 8.2c-.1 0-.7.3-1.6 1L1.8 8c1-.9 2-1.8 3-2.6 1.3-1.2 2.3-1.8 3-1.8 1.6-.2 2.5.9 2.9 3.2.4 2.5.7 4 .8 4.6.5 2 1 3 1.5 3 .4 0 1-.6 1.9-1.9.8-1.3 1.3-2.3 1.4-3 .1-1.1-.3-1.7-1.4-1.7-.5 0-1 .1-1.5.3 1-3.3 2.9-4.9 5.7-4.8 2.1.1 3.1 1.4 3 4z"/>',
    'tiktok': '<path d="M19.6 6.7a4.8 4.8 0 0 1-3.8-4.3V2h-3.4v13.6a2.9 2.9 0 0 1-5.2 1.7 2.9 2.9 0 0 1 3.2-4.5V9.3a6.3 6.3 0 1 0 5.4 6.2V8.6a8.2 8.2 0 0 0 4.8 1.5V6.7z"/>',
    'spotify': '<path d="M12 1a11 11 0 1 0 0 22 11 11 0 0 0 0-22zm5 15.9a.7.7 0 0 1-1 .2c-2.7-1.6-6.1-2-10.1-1.1a.7.7 0 1 1-.3-1.4c4.4-1 8.1-.6 11.2 1.3.3.2.4.7.2 1zm1.4-3.1a.9.9 0 0 1-1.2.3c-3.1-1.9-7.8-2.4-11.4-1.3a.9.9 0 0 1-.5-1.7c4.2-1.3 9.3-.7 12.9 1.5.4.2.5.8.2 1.2zm.1-3.2C14.8 8.4 8.7 8.2 5.2 9.3a1 1 0 1 1-.6-2c4-1.2 10.8-1 15 1.6a1 1 0 0 1-1.1 1.7z"/>',
}
def social_kind(u):
    for k in SOCIAL_ICONS:
        if k in str(u).lower(): return k
    return ''

FAQ_NOW = []
def json_ld(st, page, canon, share):
    """Structured data: the organisation on every page, plus BlogPosting on posts, Course on school pages and a breadcrumb."""
    site = st.get('site_title') or 'YWAM Santa Cruz'
    org = {'@type': 'NGO', '@id': SITE_URL + '/#org', 'name': site, 'url': SITE_URL + '/',
           'parentOrganization': {'@type': 'Organization', 'name': 'Youth With A Mission', 'url': 'https://ywam.org'}}
    if photo_ok(st.get('logo')): org['logo'] = SITE_URL + '/' + photo_ok(st['logo'])
    c = st.get('contact') or {}
    if c.get('email'): org['email'] = c['email']
    if c.get('phone'): org['telephone'] = c['phone']
    if c.get('address'):
        org['address'] = {'@type': 'PostalAddress', 'streetAddress': c.get('street', ''), 'addressLocality': c.get('city', ''),
                          'addressRegion': c.get('region', ''), 'postalCode': c.get('postal', ''), 'addressCountry': 'US'}
        org['address'] = {k: v for k, v in org['address'].items() if v}
    same = [x.get('url') for x in st.get('social') or [] if str(x.get('url', '')).startswith('https://')]
    if same: org['sameAs'] = same
    graph = [org, {'@type': 'WebSite', '@id': SITE_URL + '/#site', 'url': SITE_URL + '/', 'name': site, 'publisher': {'@id': SITE_URL + '/#org'}}]
    if page['path'] != '/':
        parts = [p for p in page['path'].strip('/').split('/') if p]
        items = [{'@type': 'ListItem', 'position': 1, 'name': 'Home', 'item': SITE_URL + '/'}]
        items.append({'@type': 'ListItem', 'position': 2, 'name': plain(page.get('title')) or parts[-1], 'item': canon})
        graph.append({'@type': 'BreadcrumbList', 'itemListElement': items})
    if page.get('type') == 'post':
        bp = {'@type': 'BlogPosting', 'headline': plain(page.get('heading') or page.get('title'))[:110], 'url': canon,
              'mainEntityOfPage': canon, 'publisher': {'@id': SITE_URL + '/#org'}}
        if page.get('date'): bp['datePublished'] = str(page['date'])
        if page.get('modified'): bp['dateModified'] = str(page['modified'])
        if page.get('author'): bp['author'] = {'@type': 'Person', 'name': page['author']}
        else: bp['author'] = {'@id': SITE_URL + '/#org'}
        if share: bp['image'] = SITE_URL + '/' + share
        graph.append(bp)
    for sc in SCHOOLS.get('schools') or []:
        if sc.get('hidden') or url(sc.get('page')) != BASE.rstrip('/') + page['path']: continue
        co = {'@type': 'Course', 'name': sc.get('name'), 'description': sc.get('summary') or page.get('description') or '',
              'url': canon, 'provider': {'@id': SITE_URL + '/#org'}}
        inst = [{'@type': 'CourseInstance', 'courseMode': 'Onsite', 'startDate': str(se['start'])[:10],
                 **({'endDate': str(se['end'])[:10]} if _d(se.get('end')) else {}),
                 'location': {'@type': 'Place', 'name': c.get('city') or 'Santa Cruz, California'}}
                for se in upcoming(sc) if _d(se.get('start'))]
        if inst: co['hasCourseInstance'] = inst
        graph.append(co)
    if FAQ_NOW:
        graph.append({'@type': 'FAQPage', 'mainEntity': [{'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a}} for q, a in FAQ_NOW]})
    return json.dumps({'@context': 'https://schema.org', '@graph': graph}, ensure_ascii=False).replace('</', '<\\/')

GENERIC_LINK = {'learn more', 'read more', 'more', 'click here', 'here', 'more info', 'find out more', 'details', 'go', 'see more'}
TOKEN_RE = re.compile(r'<h([1-6])((?:\s[^>]*)?)>(.*?)</h\1>|(<a class="btn[^"]*"[^>]*>)([^<]*)</a>', re.S)

def tidy_a11y(body):
    """Two fixes that leave what people see alone: a heading that skips a level (an h4 straight after an h1) becomes
    the next level down but keeps its look through an h3/h4 class, and a button that only says "Learn more" gets
    hidden words naming the heading above it, so screen readers and search engines know where it goes."""
    state = {'prev': 0, 'last': ''}
    def fix(m):
        if m.group(1):
            lvl, attrs, inner = int(m.group(1)), m.group(2) or '', m.group(3)
            text = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', inner)).strip()
            if text: state['last'] = text
            if state['prev'] and lvl > state['prev'] + 1:
                new = state['prev'] + 1
                look = 'h%d' % lvl
                if 'class="' in attrs: attrs = attrs.replace('class="', 'class="%s ' % look, 1)
                else: attrs += ' class="%s"' % look
                state['prev'] = new
                return '<h%d%s>%s</h%d>' % (new, attrs, inner, new)
            state['prev'] = lvl
            return m.group(0)
        tag, text = m.group(4), m.group(5)
        if text.strip().lower().rstrip('.!→ ') in GENERIC_LINK and state['last'] and 'aria-label' not in tag:
            return '%s%s<span class="sr"> about %s</span></a>' % (tag, text, esc(html.unescape(state['last'])[:80]))
        return m.group(0)
    return TOKEN_RE.sub(fix, body)

def shell(st, page, body, ctx, edit_file):
    body = tidy_a11y(body)
    FAQ_NOW[:] = ctx.get('faq') or []
    title = page.get('title') or ''
    site = st.get('site_title') or 'YWAM Santa Cruz'
    full = page.get('seo_title') or (site if page['path'] == '/' else '%s — %s' % (title, site))
    desc = page.get('description') or st.get('description') or ''
    canon = SITE_URL + page['path']
    logo = photo_ok(st.get('logo'))
    share = photo_ok(page.get('share_image') or st.get('share_image') or st.get('logo'))
    is_home = page['path'] == '/'
    secs = page.get('sections') or [{}]
    hero = bool(photo_ok((secs[0].get('background') or {}).get('src'))) or any(isinstance(x, dict) and x.get('t') == 'hero' for x in secs[0].get('items') or [])
    analytics = ''
    if st.get('analytics_cloudflare_token'):
        analytics += '<script defer src="https://static.cloudflareinsights.com/beacon.min.js" data-cf-beacon=\'{"token": "%s"}\'></script>' % esc(re.sub(r'[^A-Za-z0-9]', '', st['analytics_cloudflare_token']))
    if st.get('analytics_ga4_id'):
        analytics += '<script defer src="%s" data-ga="%s"></script>' % (esc(asset('assets/ga.js')), esc(re.sub(r'[^A-Za-z0-9-]', '', st['analytics_ga4_id'])))
    if ctx.get('uses_turnstile'):
        analytics += '<script src="https://challenges.cloudflare.com/turnstile/v0/api.js" async defer></script>'
    verify = ''.join('<meta name="google-site-verification" content="%s">\n' % esc(v) for v in st.get('google_site_verification') or [] if re.match(r'^[A-Za-z0-9_-]{20,80}$', str(v)))
    foot_links = ''.join('<a href="%s"%s>%s</a>' % (esc(url(l.get('url'))), E('settings.json|footer_links.%d.label' % i), esc(l.get('label')))
                         for i, l in enumerate(st.get('footer_links') or []))
    social = ''.join('<a href="%s" target="_blank" rel="noopener" aria-label="%s"><svg viewBox="0 0 24 24" aria-hidden="true" focusable="false">%s</svg></a>' % (
        esc(url(x.get('url'))), esc(x.get('label') or social_kind(x.get('url')).title()), SOCIAL_ICONS.get(social_kind(x.get('url')), '<circle cx="12" cy="12" r="9"/>'))
        for x in st.get('social') or [] if x.get('url'))
    c = st.get('contact') or {}
    contact = ''
    if c:
        bits = []
        if c.get('address'): bits.append('<p>%s</p>' % esc(c['address']).replace('\n', '<br>'))
        if c.get('email'): bits.append('<p><a href="mailto:%s">%s</a></p>' % (esc(c['email']), esc(c['email'])))
        if c.get('phone'): bits.append('<p><a href="tel:%s">%s</a></p>' % (esc(re.sub(r'[^0-9+]', '', c['phone'])), esc(c['phone'])))
        contact = '<div class="foot-contact"><h2>Contact</h2>%s</div>' % ''.join(bits)
    note = '<div class="foot-note"%s>%s</div>' % (E('settings.json|footer_note'), rich(st['footer_note'])) if st.get('footer_note') else ''
    ann = st.get('announcement') or {}
    banner = ''
    until = _d(ann.get('until'))
    if ann.get('text') and not (until and until < TODAY):
        t = esc(ann['text'])
        banner = '<div class="announce"%s>%s</div>' % (E('settings.json|announcement.text'),
                 '<a href="%s">%s <span aria-hidden="true">&rarr;</span></a>' % (esc(url(ann['url'])), t) if ann.get('url') else t)
    ctas = ''.join('<a class="cta cta-%d" href="%s"%s>%s</a>' % (i, esc(url(b.get('url'))), E('settings.json|header_buttons.%d.label' % i), esc(b.get('label')))
                   for i, b in enumerate((st.get('header_buttons') or [])[:2]) if b.get('label') and b.get('url'))
    service = esc(service_url(st))
    hb = (st.get('header_buttons') or [{}])[0]
    mapply = '' if not hb.get('url') or url(hb['url']) == BASE.rstrip('/') + page['path'] else \
        '<a class="m-apply" href="%s">%s <span aria-hidden="true">&rarr;</span></a>\n' % (esc(url(hb['url'])), esc(hb.get('label')))
    preload = ''.join('<link rel="preload" href="%s" as="font" type="font/woff2" crossorigin>\n' % esc(asset(p)) for p in FONT_PRELOAD)
    og_type = 'article' if page.get('type') == 'post' else 'website'
    art = ('<meta property="article:published_time" content="%s">\n' % esc(page['date'])) if page.get('type') == 'post' and page.get('date') else ''
    return """<!DOCTYPE html>
<html lang="en-US">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="{csp}">
<meta name="referrer" content="strict-origin-when-cross-origin">
<title>{full}</title>
<meta name="description" content="{desc}">
{robots}<link rel="canonical" href="{canon}">
{verify}<meta property="og:site_name" content="{site}">
<meta property="og:title" content="{ogt}">
<meta property="og:description" content="{desc}">
<meta property="og:type" content="{og_type}">
<meta property="og:url" content="{canon}">
<meta property="og:locale" content="en_US">
{og_image}{art}<meta name="twitter:card" content="summary_large_image">
<meta name="theme-color" content="{theme}">
<meta name="edit-file" content="{edit_file}">
<link rel="icon" href="{favicon}">
<link rel="apple-touch-icon" href="{touch}">
{preload}<link rel="stylesheet" href="{css}">
<link rel="alternate" type="application/rss+xml" title="{site} blog" href="{feed}">
<script defer src="{js}"></script>
<script type="application/ld+json">{ld}</script>
{analytics}</head>
<body class="{body_cls}" data-form-service="{service}">
<a class="skip" href="#main">Skip to content</a>
<div class="progress" aria-hidden="true"></div>
{banner}<div class="head-wrap{wrap_cls}">
<header class="head{head_cls}">
<a class="brand" href="{home}" aria-label="{site} home">{logo}</a>
{nav}
<div class="ctas">{ctas}</div>
<button type="button" class="search-btn" aria-label="Search this site" aria-haspopup="dialog"><svg viewBox="0 0 24 24" aria-hidden="true" focusable="false"><circle cx="10.5" cy="10.5" r="6.5"/><path d="M15.5 15.5 21 21"/></svg></button>
<button type="button" class="menu-btn" aria-expanded="false" aria-controls="mobile-menu" aria-label="Open menu"><span></span><span></span><span></span></button>
</header>
</div>
<div class="mobile-menu" id="mobile-menu" hidden>
<button type="button" class="menu-close" aria-label="Close menu">&times;</button>
{mnav}
<div class="m-ctas">{ctas}</div>
</div>
<main id="main">
{body}
</main>
<footer class="foot">
<div class="foot-grid">
<div class="foot-brand">{flogo}<p class="tagline" data-edit="settings.json|tagline">{tagline}</p><nav class="social" aria-label="Social media">{social}</nav></div>
{contact}<nav class="foot-links" aria-label="Footer"><h2>Explore</h2>{foot_links}</nav>
</div>
{note}<p class="copy">&copy; {year} {site} · A ministry of <a href="https://ywam.org" target="_blank" rel="noopener">Youth With A Mission</a></p>
</footer>
<button type="button" class="to-top" aria-label="Back to top">&uarr;</button>
{mapply}<dialog class="search" aria-label="Search this site"><form class="search-f" role="search"><label class="sr" for="q">Search</label><input id="q" type="search" placeholder="Search programs, dates, stories…" autocomplete="off" spellcheck="false" data-index="{sindex}"><button type="button" class="search-x" aria-label="Close search">&times;</button></form><p class="search-n" role="status" aria-live="polite"></p><ul class="search-r"></ul></dialog>
<dialog class="lightbox" aria-label="Photo viewer"><button type="button" class="lb-close" aria-label="Close">&times;</button><img alt=""><p class="lb-cap"></p></dialog>
</body>
</html>
""".format(csp=esc(csp(st, ctx)), full=esc(full), desc=esc(desc), canon=esc(canon), ogt=esc(page.get('seo_title') or title or site),
           robots='' if INDEXING and not page.get('noindex') else '<meta name="robots" content="noindex">\n', verify=verify,
           og_image=('<meta property="og:image" content="%s">\n' % esc(SITE_URL + '/' + share)) if share else '', art=art, og_type=og_type,
           theme=esc(st.get('theme_color') or '#0f3b4c'),
           edit_file=esc(edit_file), favicon=esc(asset(st.get('favicon') or 'assets/favicon.png')), touch=esc(asset(st.get('touch_icon') or st.get('favicon') or 'assets/favicon.png')),
           preload=preload, css=esc(asset('assets/site.css?v=' + ctx['v'])), js=esc(asset('assets/site.js?v=' + ctx['v'])), feed=esc(asset('feed.xml')),
           ld=json_ld(st, page, canon, share), analytics=analytics,
           body_cls=('home' if is_home else 'type-' + (page.get('type') if page.get('type') in PAGE_TYPES else 'page')) + (' has-hero' if hero else ''), service=service,
           banner=banner, tagline=esc(st.get('tagline')), head_cls=' over' if hero else '', wrap_cls=' over-wrap' if hero else '', home=esc(asset('')), site=esc(site),
           logo=img_tag(logo, site + ' logo', '180px', 'logo', 'settings.json|logo', lazy=False) if logo else esc(site),
           flogo=img_tag(photo_ok(st.get('footer_logo')) or logo, site, '160px', 'flogo') if (st.get('footer_logo') or logo) else '',
           nav=nav_html(st, 'nav'), mnav=nav_html(st, 'mnav'), ctas=ctas, body=body, foot_links=foot_links, social=social, contact=contact,
           note=note, year=TODAY.year, sindex=esc(asset('search.json')), mapply=mapply)

# ---------------------------------------------------------------- page bodies
TONES = ('sand', 'sea', 'sage', 'clay', 'dark', 'mist')
def section_html(sec, key, ctx, page_type, first=False):
    ctx['sec_i'] = int(key.rsplit('.', 1)[-1]) if key.rsplit('.', 1)[-1].isdigit() else 9
    bg = sec.get('background') or {}
    items = render_items(sec.get('items'), key + '.items', ctx, top=True)
    extra = ' sec-btnmap' if any(is_btnmap(x) for x in sec.get('items') or []) else ''
    if bg.get('tone') in TONES: extra += ' tone-' + bg['tone']
    only_title = len(sec.get('items') or []) == 1 and (sec['items'][0].get('t') == 'text') and '<h1' in str(sec['items'][0].get('html'))
    if first and only_title: extra += ' sec-hero' if photo_ok(bg.get('src')) else ' sec-title'
    if sec.get('full'):   # edge to edge (the full-screen opening)
        return '<section class="sec-full%s" id="%s">%s</section>' % (extra, esc(sec.get('id')), render_items(sec.get('items'), key + '.items', ctx))
    if photo_ok(bg.get('src')):
        focus = bg.get('focus') or '0.5,0.5'
        try: fx, fy = [float(x) * 100 for x in focus.split(',')]
        except Exception: fx = fy = 50
        im = img_tag(bg['src'], '', '100vw', 'bg', key + '.background.src', lazy=ctx['first_bg_done'],
                     extra='style="object-position:%.0f%% %.0f%%"' % (fx, fy))
        ctx['first_bg_done'] = True
        return '<section class="sec sec-img%s" id="%s">%s<div class="sec-in">%s</div></section>' % (extra, esc(sec.get('id')), im, items)
    return '<section class="sec%s" id="%s"><div class="sec-in">%s</div></section>' % (extra, esc(sec.get('id')), items)

SHARE = [('Facebook', 'https://www.facebook.com/sharer/sharer.php?u=%s'), ('Twitter', 'https://twitter.com/intent/tweet?url=%s'),
         ('Tumblr', 'https://www.tumblr.com/share/link?url=%s'), ('Pinterest', 'https://www.pinterest.com/pin/create/link/?url=%s')]

def post_footer(page, ctx):
    """Share links and the previous/next post in the same place, as the old blog pages had."""
    u = urllib.parse.quote(SITE_URL + page['path'], safe='')
    share = ''.join('<a href="%s" target="_blank" rel="noopener">%s</a>' % (esc(f % u), n) for n, f in SHARE)
    nav = ''
    prev, nxt = (ctx.get('siblings') or {}).get(page['path'], (None, None))
    if prev: nav += '<a class="pn-prev" href="%s"><span>Previous</span>%s</a>' % (esc(url(prev['url'])), esc(prev.get('title')))
    if nxt: nav += '<a class="pn-next" href="%s"><span>Next</span>%s</a>' % (esc(url(nxt['url'])), esc(nxt.get('title')))
    return '<div class="post-share" aria-label="Share">%s</div>%s' % (share, '<nav class="post-nav" aria-label="More posts">%s</nav>' % nav if nav else '')

def first_photo(x):
    if isinstance(x, dict):
        if x.get('t') == 'image' and photo_ok(x.get('src')): return x['src']
        for v in x.values():
            r = first_photo(v)
            if r: return r
    elif isinstance(x, list):
        for v in x:
            r = first_photo(v)
            if r: return r
    return ''

def list_posts(page, auto):
    """The blog list: the entries typed into the list page, plus every blog post page not already listed, newest first.
    Returns (entry, index in the page's own list or None)."""
    own = [(p, j) for j, p in enumerate(page.get('posts') or [])]
    if page.get('auto_posts', True) is not False:
        have = {'/' + str(p.get('page') or p.get('url') or '').strip('/') + '/' for p, _ in own}
        own += [(p, None) for p in auto if p['url'] not in have]
    return sorted(own, key=lambda e: str(e[0].get('date') or ''), reverse=True)

def body_for(page, ef, ctx):
    secs = page.get('sections') or []
    typ = page.get('type')
    out = []
    for i, s in enumerate(secs):
        key = '%s|sections.%d' % (ef, i)
        if typ in ('index', 'page') or s.get('id') == 'intro' or (typ == 'list' and i == 0):
            out.append(section_html(s, key, ctx, typ, first=(i == 0)))
        elif typ == 'post':
            if i: continue   # every section of a post goes into one article (below)
            items = [x for sec in secs for x in (sec.get('items') or [])]
            meta = ''
            if page.get('date'):
                meta = '<p class="post-meta"><time datetime="%s">%s</time>%s</p>' % (esc(str(page['date'])[:10]), fmt_date(page['date']),
                       (' · ' + esc(page['author'])) if page.get('author') else '')
            out.append('<article class="post"><h1 class="post-title"%s>%s</h1>%s<div class="post-body">%s</div>%s</article>' % (
                E(ef + '|heading'), esc(page.get('heading') or page.get('title')), meta, render_items(items, key + '.items', ctx),
                post_footer(page, ctx)))
        elif s.get('items') or typ != 'list':
            out.append('<div class="content%s">%s</div>' % (' sec-btnmap' if any(is_btnmap(x) for x in s.get('items') or []) else '',
                                                          render_items(s.get('items'), key + '.items', ctx, top=True)))
    if typ == 'list':
        cards = []
        for p, j in list_posts(page, ctx.get('auto_posts') or []):
            k = '%s|posts.%d' % (ef, j) if j is not None else ''
            im = img_tag(p.get('image'), p.get('title'), '(max-width: 640px) 100vw, 33vw', edit=k + '.image')
            # a "link post" sends its title to an outside site, and its photo and Read More to the post page
            page_url = url(p.get('page') or p.get('url'))
            cards.append('<article class="card"><a class="card-img" href="%s" tabindex="-1" aria-hidden="true">%s</a><a class="card-title" href="%s"%s>%s</a>'
                         '%s<div class="card-ex"%s>%s</div><a class="more" href="%s" aria-label="Read more: %s">Read More <span aria-hidden="true">&rarr;</span></a></article>' % (
                esc(page_url), im, esc(url(p.get('url'))), E(k + '.title'), esc(p.get('title')),
                '<p class="card-date"><time datetime="%s">%s</time></p>' % (esc(str(p['date'])[:10]), fmt_date(p['date'])) if p.get('date') else '',
                E(k + '.excerpt'), rich(p.get('excerpt')), esc(page_url), esc(p.get('title'))))
        out.append('<div class="content"><div class="cards">%s</div></div>' % ''.join(cards))
    cs = (ctx.get('st') or {}).get('contact_strip') or {}
    if cs and page.get('contact_strip', True) is not False:
        form = {'t': 'form', 'name': 'Contact form (%s)' % (page.get('title') or page.get('path')), 'button': cs.get('button') or 'Send',
                'thanks': cs.get('thanks') or 'Thanks for contacting us! We will get back to you soon.',
                'fields': [{'type': 'text', 'label': 'Your Name', 'required': True}, {'type': 'email', 'label': 'Your Email', 'required': True},
                           {'type': 'textarea', 'label': 'How can we help?', 'required': True}]}
        out.append('<section class="sec contact-strip tone-sea" id="contact" aria-labelledby="cs-h"><div class="sec-in"><div class="cs-grid"><div class="cs-copy">'
                   '<p class="kicker"%s>%s</p><h2 id="cs-h"%s>%s</h2></div>%s</div></div></section>' % (
                       E('settings.json|contact_strip.heading'), esc(cs.get('heading')), E('settings.json|contact_strip.subheading'),
                       esc(cs.get('subheading') or 'Contact Us'), form_html(form, '', ctx)))
    return '\n'.join(out)

# ---------------------------------------------------------------- build
def file_hash(*paths):
    h = hashlib.sha1()
    for p in paths: h.update(open(p, 'rb').read())
    return h.hexdigest()[:10]

def main():
    st = json.load(open(os.path.join(CONTENT, 'settings.json'), encoding='utf-8'))
    sp = os.path.join(CONTENT, 'schools.json')
    if os.path.exists(sp): SCHOOLS.update(json.load(open(sp, encoding='utf-8')))
    for sc in SCHOOLS.get('schools') or []:
        for se in sc.get('sessions') or []:
            for k in ('start', 'end'):
                if se.get(k) and not _d(se[k]): print('schools.json: %s %s %r is not a YYYY-MM-DD date' % (sc.get('id'), k, se[k]), file=sys.stderr)
    posts_feed = []
    if os.path.exists(OUT): shutil.rmtree(OUT)
    os.makedirs(OUT)
    shutil.copytree(os.path.join(ROOT, 'assets'), os.path.join(OUT, 'assets'))
    if os.path.isdir(os.path.join(ROOT, 'admin')):
        shutil.copytree(os.path.join(ROOT, 'admin'), os.path.join(OUT, 'admin'))
    v = file_hash(os.path.join(ROOT, 'assets', 'site.css'), os.path.join(ROOT, 'assets', 'site.js'))
    pages_dir = os.path.join(CONTENT, 'pages')
    sitemap = []
    siblings, auto_posts, lists, search = {}, [], [], []
    for f in sorted(os.listdir(pages_dir)):
        if not f.endswith('.json') or '--tag--' in f: continue
        lp = json.load(open(os.path.join(pages_dir, f), encoding='utf-8'))
        if lp.get('type') == 'list': lists.append(lp)
        name = f[:-5]
        if lp.get('type') == 'post' and not lp.get('hidden') and re.match(r'^[a-z0-9][a-z0-9-]*$', name):
            auto_posts.append({'title': lp.get('heading') or lp.get('title') or name, 'url': '/' + '/'.join(name.split('--')) + '/',
                               'date': str(lp.get('date') or '')[:10], 'excerpt': lp.get('excerpt') or esc(lp.get('description') or ''),
                               'image': photo_ok(lp.get('share_image')) or first_photo(lp.get('sections'))})
    for lp in lists:
        posts = [dict(p, url=p.get('page') or p.get('url')) for p, _ in list_posts(lp, auto_posts) if p.get('url')]
        for i, p in enumerate(posts):
            key = '/' + str(p['url']).strip('/') + '/'
            siblings.setdefault(key, (posts[i - 1] if i else None, posts[i + 1] if i + 1 < len(posts) else None))
    for f in sorted(os.listdir(pages_dir)):
        if not f.endswith('.json'): continue
        page = json.load(open(os.path.join(pages_dir, f), encoding='utf-8'))
        if page.get('hidden'): continue
        # the address always comes from the file name (home.json = /, east-bay--berkeley.json = /east-bay/berkeley/)
        name = f[:-5]
        if not re.match(r'^[a-z0-9][a-z0-9-]*$', name) or name.split('--')[0] in RESERVED:
            print('skipping page with a reserved or odd file name', f, file=sys.stderr); continue
        path = '/' if name == 'home' else '/' + '/'.join(name.split('--')) + '/'
        if page.get('path') not in (None, path): print('note: %s says path %r; using %r' % (f, page.get('path'), path), file=sys.stderr)
        page['path'] = path
        if page.get('type') not in PAGE_TYPES: page['type'] = 'page'
        ef = 'pages/' + f
        ctx = {'v': v, 'forms': 0, 'code': False, 'first_bg_done': False, 'siblings': siblings, 'auto_posts': auto_posts, 'turnstile': st.get('turnstile_site_key'), 'st': st}
        body = body_for(page, ef, ctx)
        doc = shell(st, page, body, ctx, ef)
        dest = os.path.join(OUT, path.strip('/'), 'index.html')
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        open(dest, 'w', encoding='utf-8').write(doc)
        if not page.get('noindex'):
            words = re.sub(r'\s+', ' ', html.unescape(re.sub(r'<(script|style|form)\b.*?</\1>|<[^>]+>', ' ', body, flags=re.S))).strip()
            search.append({'t': plain(page.get('heading') or page.get('title')), 'u': BASE.rstrip('/') + path, 'd': page.get('description') or '', 'x': words[:2000]})
        if not page.get('noindex'): sitemap.append((SITE_URL + path, str(page.get('modified') or page.get('date') or '')[:10]))
        if page['type'] == 'post' and page.get('date'): posts_feed.append(page)
    # photos: originals plus the resized copies
    shutil.copytree(os.path.join(CONTENT, 'uploads'), os.path.join(OUT, 'uploads'))
    for size in list(SIZES) + ['max']:
        d = os.path.join(ROOT, '_cache', 'w%s' % size)
        if os.path.isdir(d): shutil.copytree(d, os.path.join(OUT, 'uploads', 'w%s' % size))
    # old addresses -> new pages (the old WordPress addresses, content/redirects.json)
    rp = os.path.join(CONTENT, 'redirects.json')
    for r in (json.load(open(rp)).get('redirects', []) if os.path.exists(rp) else []):
        src, dst = str(r.get('from', '')), url(r.get('to'))
        # (a %20 in an old address is a space in the folder name, which is how GitHub Pages serves it)
        if not re.match(r'^/([a-z0-9][a-z0-9_-]*(%20[a-z0-9_-]+)*/)+$', src): continue
        folder = urllib.parse.unquote(src).strip('/')
        if os.path.exists(os.path.join(OUT, folder, 'index.html')): continue
        os.makedirs(os.path.join(OUT, folder), exist_ok=True)
        open(os.path.join(OUT, folder, 'index.html'), 'w').write(
            '<!DOCTYPE html><meta charset="utf-8"><title>Moved</title><meta name="robots" content="noindex"><link rel="canonical" href="%s">'
            '<meta http-equiv="refresh" content="0; url=%s"><a href="%s">This page has moved.</a>\n' % (esc(SITE_URL + r.get('to', '/')), esc(dst), esc(dst)))
    # the site search (site.js loads this only when someone opens the search)
    open(os.path.join(OUT, 'search.json'), 'w', encoding='utf-8').write(json.dumps(search, ensure_ascii=False, separators=(',', ':')))
    open(os.path.join(OUT, 'sitemap.xml'), 'w').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n%s</urlset>\n'
        % ''.join('<url><loc>%s</loc>%s</url>\n' % (esc(u), '<lastmod>%s</lastmod>' % esc(m) if _d(m) else '') for u, m in sitemap))
    # RSS feed of the newest blog posts
    from email.utils import format_datetime
    from datetime import datetime, timezone
    items = []
    for p in sorted(posts_feed, key=lambda p: str(p['date']), reverse=True)[:20]:
        d = _d(p['date'])
        items.append('<item><title>%s</title><link>%s</link><guid>%s</guid><pubDate>%s</pubDate><description>%s</description></item>' % (
            esc(plain(p.get('heading') or p.get('title'))), esc(SITE_URL + p['path']), esc(SITE_URL + p['path']),
            format_datetime(datetime(d.year, d.month, d.day, 12, tzinfo=timezone.utc)), esc(p.get('description') or '')))
    open(os.path.join(OUT, 'feed.xml'), 'w', encoding='utf-8').write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<rss version="2.0"><channel><title>%s</title><link>%s/</link><description>%s</description><language>en-us</language>\n%s\n</channel></rss>\n'
        % (esc(st.get('site_title')), esc(SITE_URL), esc(st.get('description') or st.get('tagline') or ''), '\n'.join(items)))
    open(os.path.join(OUT, 'robots.txt'), 'w').write(
        ('User-agent: *\nDisallow: /admin/\nSitemap: %s/sitemap.xml\n' % SITE_URL) if INDEXING else 'User-agent: *\nDisallow: /\n')
    if st.get('domain'): open(os.path.join(OUT, 'CNAME'), 'w').write(st['domain'].strip() + '\n')
    open(os.path.join(OUT, '.nojekyll'), 'w').write('')
    nf = {'path': '/404/', 'title': 'Page not found', 'type': 'page', 'sections': [{'id': 'main', 'items': [
        {'t': 'text', 'html': st.get('not_found_html') or '<h1>Page not found</h1><p>Sorry, that page isn’t here. It may have moved when our website was rebuilt.</p><p>These may help:</p>'},
        {'t': 'text', 'html': '<ul>' + ''.join('<li><a href="%s">%s</a></li>' % (esc(l.get('url')), esc(l.get('label'))) for l in st.get('not_found_links') or []) + '</ul>'} if st.get('not_found_links') else {'t': 'spacer'},
        {'t': 'button', 'text': 'Go to the home page', 'url': '/', 'size': 'small', 'align': 'left'}]}], 'noindex': True}
    nctx = {'v': v, 'forms': 0, 'first_bg_done': False}
    open(os.path.join(OUT, '404.html'), 'w').write(shell(st, nf, body_for(nf, '', nctx), nctx, ''))
    print('built %d pages into %s' % (len(sitemap), os.path.relpath(OUT, ROOT)))

if __name__ == '__main__':
    main()
