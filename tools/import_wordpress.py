#!/usr/bin/env python3
"""One-time import of the old WordPress (Divi) site into content/.

Reads the pages saved by tools/audit/crawl.py (audit/source/pages/**/index.html) and the
WordPress REST answers (audit/source/api/*.json) and writes:

  content/pages/*.json   one file per page or post, in the block format build.py renders
  content/uploads/       the photos and documents the pages use (original size where we have it)
  content/redirects.json old address -> new address, for addresses that change
  audit/import-report.md what was imported, what was left out and why

Text is copied word for word. Nothing is made up: dates, prices and wording come only from the
old pages. Layout (colours, fonts, spacing) is left to the new design.

    python3 tools/import_wordpress.py            # import everything
    python3 tools/import_wordpress.py --only /donate/
"""
import argparse, hashlib, html, json, os, re, shutil, sys, urllib.parse, urllib.request
from datetime import datetime, timezone

try:
    from bs4 import BeautifulSoup, NavigableString, Tag
except ImportError:
    sys.exit('pip install beautifulsoup4')

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
AUDIT = os.path.join(ROOT, 'audit')
PAGES_SRC = os.path.join(AUDIT, 'source', 'pages')
FILES_SRC = os.path.join(AUDIT, 'source', 'files', 'ywamsantacruz.com')
CONTENT = os.path.join(ROOT, 'content')
UPLOADS = os.path.join(CONTENT, 'uploads')
OLD = 'https://ywamsantacruz.com'

# Old address -> new address. Everything else keeps its address.
MOVES = {
    '/1131-2/': '/blog/',
    '/1131-2/page/2/': '/blog/',
    '/ignite1__trashed/application/': '/ignite/application/',
    '/sustainable%20living/': '/sustainable-living/',
    '/sustainable living/': '/sustainable-living/',
    '/author/lindsay/': '/blog/',
    '/author/shane/': '/blog/',
    '/category/uncategorized/': '/blog/',
    '/hello-world/': '/blog/',       # WordPress's sample post ("Welcome to WordPress..."), not ministry content
    '/worshiptrack/': '/music/',     # 404 on the old site; /dts/ linked its MUSIC heading here
}
SKIP = {'/1131-2/page/2/', '/sustainable%20living/', '/author/lindsay/', '/author/shane/',
        '/category/uncategorized/', '/hello-world/', '/ignite/application/', '/imunify-bot-check', '/worshiptrack/'}

REPORT = []          # lines for audit/import-report.md
LEFT_OUT = []        # (page, what, why)
MEDIA = {}           # old url -> uploads/name
BY_HASH = {}         # sha1 of a file -> uploads/name
TAKEN = set()        # names used in content/uploads (without extension)
MISSING_MEDIA = []


def log(*a): print(*a, file=sys.stderr)


# ---------------------------------------------------------------- media
def local_file(u):
    """Path of a saved copy of an old-site file, preferring the original over a -WxH or -scaled copy."""
    p = urllib.parse.urlparse(urllib.parse.urljoin(OLD + '/', u))
    if p.netloc and p.netloc not in ('ywamsantacruz.com', 'www.ywamsantacruz.com'): return None, None
    path = urllib.parse.unquote(p.path)
    base = re.sub(r'-\d+x\d+(?=\.\w+$)', '', path)
    for cand in (base, path):
        f = os.path.join(FILES_SRC, cand.lstrip('/'))
        if os.path.isfile(f): return f, cand
    return None, base


def fetch(path):
    """Download a file the crawl did not keep (the crawl kept only linked files)."""
    dest = os.path.join(AUDIT, '_fetch', path.lstrip('/'))
    if os.path.isfile(dest): return dest
    try:
        req = urllib.request.Request(OLD + urllib.parse.quote(path), headers={'User-Agent': 'Mozilla/5.0 (site migration)'})
        with urllib.request.urlopen(req, timeout=60) as r: data = r.read()
    except Exception as e:
        log('  could not fetch', path, e)
        return None
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    open(dest, 'wb').write(data)
    return dest


def media(u):
    """Old file url -> 'uploads/<name>' (copied into content/uploads). '' when it cannot be had."""
    if not u: return ''
    u = html.unescape(u.strip())
    if u in MEDIA: return MEDIA[u]
    f, path = local_file(u)
    if not f and path:
        f = fetch(path)  # the original, if the -WxH copy was all we had
        if not f:
            f = fetch(urllib.parse.unquote(urllib.parse.urlparse(urllib.parse.urljoin(OLD + '/', u)).path))
    if not f:
        MISSING_MEDIA.append(u); MEDIA[u] = ''
        return ''
    digest = hashlib.sha1(open(f, 'rb').read()).hexdigest()
    if digest in BY_HASH:            # the same file uploaded twice (IMG_5383 and IMG_5383-2): keep one copy
        MEDIA[u] = BY_HASH[digest]
        return MEDIA[u]
    m = re.search(r'/uploads/(\d{4})/(\d\d)/([^/]+)$', path or '')
    name = os.path.basename(f) if not m else os.path.basename(path)
    name = re.sub(r'[^A-Za-z0-9._-]+', '-', name)
    name = re.sub(r'-scaled(?=\.\w+$)', '', name)
    dest = os.path.join(UPLOADS, name)
    if os.path.splitext(name)[0].lower() in TAKEN:
        stem, ext = os.path.splitext(name)
        name = '%s-%s%s' % (stem, (m.group(1) + m.group(2)) if m else 'b', ext)
        dest = os.path.join(UPLOADS, name)
    os.makedirs(UPLOADS, exist_ok=True)
    name = save_web_copy(f, dest)
    TAKEN.add(os.path.splitext(name)[0].lower())
    MEDIA[u] = BY_HASH[digest] = 'uploads/' + name
    return MEDIA[u]


def save_web_copy(src, dest):
    """Copy a file into content/uploads at a sensible size for the web. The originals stay in audit/source/files.
    Photos saved as PNG without transparency become JPEG; big JPEGs are re-saved at most 2400px on the long side."""
    name = os.path.basename(dest)
    if not name.lower().endswith(('.jpg', '.jpeg', '.png')):
        shutil.copyfile(src, dest)
        return name
    try:
        from PIL import Image
        im = Image.open(src)
        if im.format in ('PNG', 'JPEG'):
            opaque = im.mode in ('RGB', 'L') or (im.mode == 'RGBA' and im.getextrema()[3][0] == 255)
            if im.format == 'PNG' and opaque and os.path.getsize(src) > 400_000:
                name = os.path.splitext(name)[0] + '.jpg'
                dest = os.path.join(os.path.dirname(dest), name)
            if dest.lower().endswith(('.jpg', '.jpeg')) and (os.path.getsize(src) > 600_000 or im.format == 'PNG'):
                im = im.convert('RGB')
                im.thumbnail((2400, 2400))
                im.save(dest, 'JPEG', quality=84, optimize=True, progressive=True)
                if im.format == 'JPEG' and os.path.getsize(dest) > os.path.getsize(src): shutil.copyfile(src, dest)
                return name
    except Exception as e:
        log('  image problem', src, e)
    shutil.copyfile(src, dest)
    return name


# ---------------------------------------------------------------- links
def new_url(href):
    """An old-site link -> the link on the new site (same-site links become /path/)."""
    if not href: return ''
    href = html.unescape(href.strip())
    if href.startswith(('mailto:', 'tel:', '#')): return href
    p = urllib.parse.urlparse(urllib.parse.urljoin(OLD + '/', href))
    if p.netloc in ('ywamsantacruz.com', 'www.ywamsantacruz.com'):
        if '/wp-content/uploads/' in p.path:
            m = media(href)
            return m or href
        path = p.path or '/'
        if not path.endswith('/') and '.' not in path.rsplit('/', 1)[-1]: path += '/'
        path = MOVES.get(urllib.parse.unquote(path), MOVES.get(path, path))
        return path + ('#' + p.fragment if p.fragment else '')
    return href


# ---------------------------------------------------------------- rich text
KEEP = {'p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'strong', 'b', 'em', 'i', 'u', 'a', 'br', 'ul', 'ol', 'li', 'blockquote', 's', 'sup', 'sub'}
DROP = {'script', 'style', 'noscript', 'form', 'iframe', 'svg', 'img', 'figure', 'video', 'audio', 'button', 'select', 'textarea', 'input'}
HEADS = {'h5': 'h4', 'h6': 'h4'}


class Page:
    def __init__(self): self.h1 = False


def clean(el, pg, align=None):
    """Element -> rich text in the build.py allow-list. Keeps words and links, drops layout."""
    out = []

    def walk(n, inline_bold=False):
        for c in n.children:
            if isinstance(c, NavigableString):
                if c.__class__.__name__ in ('Comment', 'Doctype', 'Declaration', 'ProcessingInstruction'): continue
                out.append(html.escape(str(c), quote=False))
                continue
            if not isinstance(c, Tag): continue
            t = c.name
            if t in DROP: continue
            style = (c.get('style') or '').replace(' ', '').lower()
            bold = 'font-weight:bold' in style or 'font-weight:700' in style or 'font-weight:600' in style
            ital = 'font-style:italic' in style
            if t in KEEP:
                t = {'b': 'strong', 'i': 'em'}.get(t, t)
                t = HEADS.get(t, t)
                if t == 'h1':
                    if pg.h1: t = 'h2'
                    else: pg.h1 = True
                if t == 'br': out.append('<br>'); continue
                attrs = ''
                if t == 'a':
                    href = new_url(c.get('href'))
                    if not href or href == '#': walk(c); continue
                    attrs = ' href="%s"' % html.escape(href)
                    if c.get('target') == '_blank': attrs += ' target="_blank"'
                if t in ('p', 'h1', 'h2', 'h3', 'h4') and align in ('center', 'right'): attrs += ' class="ta-%s"' % align
                out.append('<%s%s>' % (t, attrs)); walk(c); out.append('</%s>' % t)
            elif t == 'div' and not c.find(['p', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'ul', 'ol', 'div']) and c.get_text(strip=True):
                # a bare <div>line</div> is a paragraph
                out.append('<p%s>' % (' class="ta-%s"' % align if align in ('center', 'right') else '')); walk(c); out.append('</p>')
            elif bold and c.get_text(strip=True):
                out.append('<strong>'); walk(c); out.append('</strong>')
            elif ital and c.get_text(strip=True):
                out.append('<em>'); walk(c); out.append('</em>')
            else:
                walk(c)
    walk(el)
    s = ''.join(out)
    s = re.sub(r'\s+', ' ', s)
    s = s.replace('\xa0', ' ')
    s = re.sub(r'<(p|h\d|strong|em|u|li)( [^>]*)?>\s*</\1>', '', s)
    s = re.sub(r'<(p|h\d|strong|em|u|li)( [^>]*)?>\s*</\1>', '', s)
    s = re.sub(r'\s*(</?(?:p|h\d|ul|ol|li|blockquote)[^>]*>)\s*', r'\1', s)
    s = re.sub(r'<p( [^>]*)?>(<p( [^>]*)?>)', r'\2', s)
    s = s.replace('</p></p>', '</p>')
    s = s.strip()
    # loose text with no block around it becomes a paragraph
    if s and not re.match(r'<(p|h\d|ul|ol|blockquote)\b', s):
        s = '<p%s>%s</p>' % (' class="ta-%s"' % align if align in ('center', 'right') else '', s)
    return s


def align_of(m):
    cls = ' '.join(m.get('class') or [])
    a = re.search(r'et_pb_(?:text|module)_align_(left|center|right)|et_pb_button_alignment_(left|center|right)', cls)
    return (a.group(1) or a.group(2)) if a else None


# ---------------------------------------------------------------- forms
def gf_options(g):
    opts = [o.get_text(strip=True) for o in g.select('option') if o.get('value', '') != '' or o.get_text(strip=True)]
    if not opts:
        opts = [l.get_text(' ', strip=True) for l in g.select('.gchoice label, .gfield_radio label, .gfield_checkbox label')]
    return [o for o in opts if o and o.lower() not in ('select all',)]


def gf_label(g):
    l = g.select_one('.gfield_label, legend.gfield_label, label')
    if not l: return ''
    l = l.__copy__()
    for r in l.select('.gfield_required'): r.decompose()
    return l.get_text(' ', strip=True).rstrip('*').strip()


def gravity_form(f, pg, page):
    """A Gravity Forms <form> -> a form block with the same questions, steps and options."""
    fields = []
    steps = [s.get_text(' ', strip=True) for s in f.select('.gf_step_label')]
    pages = f.select('.gform_page') or [f]
    for pi, gp in enumerate(pages):
        if len(pages) > 1:
            first = gp.select_one('.gsection_title')
            label = steps[pi] if pi < len(steps) else (first.get_text(' ', strip=True) if first else 'Step %d' % (pi + 1))
            fields.append({'type': 'step', 'label': label})
        for g in gp.select('.gfield'):
            cls = ' '.join(g.get('class') or [])
            if 'gfield_visibility_hidden' in cls or 'gform_hidden' in cls or 'gfield--type-honeypot' in cls: continue
            m = re.search(r'gfield--type-([a-z_]+)', cls)
            kind = m.group(1) if m else 'text'
            req = 'gfield_contains_required' in cls
            label = gf_label(g)
            desc = g.select_one('.gfield_description')
            help_ = desc.get_text(' ', strip=True) if desc and 'validation_message' not in ' '.join(desc.get('class') or []) else ''
            fd = None
            if kind == 'section':
                t = g.select_one('.gsection_title')
                fd = {'type': 'heading', 'label': t.get_text(' ', strip=True) if t else label}
                d = g.select_one('.gsection_description')
                if d and d.get_text(strip=True): fd['html'] = clean(d, pg)
                if not fd['label'] and not fd.get('html'): continue
            elif kind == 'html':
                fd = {'type': 'note', 'html': clean(g, pg)}
            elif kind in ('text', 'website', 'number', 'email', 'phone', 'date', 'textarea', 'name', 'address', 'select', 'radio', 'checkbox', 'consent', 'time', 'fileupload', 'list', 'multiselect'):
                typ = {'website': 'text', 'checkbox': 'checkboxes', 'multiselect': 'checkboxes', 'consent': 'checkboxes', 'time': 'text', 'list': 'textarea'}.get(kind, kind)
                if kind == 'name' and len(g.select('input')) < 2: typ = 'text'
                fd = {'type': typ, 'label': label}
                if typ in ('select', 'radio', 'checkboxes'):
                    fd['options'] = gf_options(g)
                    if kind == 'consent' and not fd['options']: fd['options'] = [label]
                if kind == 'fileupload':
                    LEFT_OUT.append((page, 'file upload field "%s"' % label, 'the form mailer does not take files; the form asks for the file by email instead'))
                    fd = {'type': 'note', 'html': '<p><strong>%s</strong> — please email this to us.</p>' % html.escape(label)}
            if fd is None:
                LEFT_OUT.append((page, 'form field of type %s ("%s")' % (kind, label), 'no equivalent field type'))
                continue
            if req and fd['type'] not in ('heading', 'note', 'step'): fd['required'] = True
            if help_ and fd['type'] not in ('heading', 'note'): fd['help'] = help_
            fields.append(fd)
    title = f.find_previous(class_='gform_title')
    btn = f.select_one('.gform_footer input[type=submit], .gform_page_footer input[type=submit], button[type=submit]')
    conf = ''
    return {'t': 'form', 'name': '%s form' % page_title_short(page), 'fields': fields,
            'button': (btn.get('value') or btn.get_text(strip=True)) if btn else 'Submit',
            'thanks': conf or 'Thank you! We received your form and will be in touch soon.',
            'source': 'Gravity Forms #%s' % (f.get('data-formid') or f.get('id', '').replace('gform_', ''))}


def divi_form(m, page):
    fields = []
    for p in m.select('.et_pb_contact_field'):
        inp = p.select_one('input, textarea, select')
        if not inp or inp.get('type') in ('hidden', 'submit'): continue
        lab = p.select_one('label')
        label = (inp.get('placeholder') or (lab.get_text(' ', strip=True) if lab else '') or inp.get('data-original_id') or '').strip()
        ft = p.get('data-type') or ('textarea' if inp.name == 'textarea' else 'input')
        typ = {'email': 'email', 'text': 'textarea', 'input': 'text'}.get(ft, 'text')
        if 'email' in (inp.get('name') or '') or 'email' in label.lower(): typ = 'email'
        if 'name' in (inp.get('name') or '') and typ == 'text': typ = 'text'
        fd = {'type': typ, 'label': label}
        if inp.get('data-required_mark') == 'required' or p.get('data-required_mark') == 'required': fd['required'] = True
        fields.append(fd)
    btn = m.select_one('button')
    msg = m.select_one('.et-pb-contact-message')
    return {'t': 'form', 'name': '%s contact form' % page_title_short(page), 'fields': fields,
            'button': btn.get_text(strip=True) if btn else 'Submit', 'thanks': 'Thanks for contacting us'}


TITLES = {}
def page_title_short(path): return TITLES.get(path, path.strip('/') or 'Home')


# ---------------------------------------------------------------- modules
def span_of(col):
    m = re.search(r'et_pb_column_(\d)_(\d)', ' '.join(col.get('class') or []))
    return max(1, round(12 * int(m.group(1)) / int(m.group(2)))) if m else 12


def module_blocks(m, pg, page, styles):
    classes = set(m.get('class') or [])
    cls = ' '.join(m.get('class') or [])
    al = align_of(m)
    out = []
    if 'et_pb_menu' in classes: return out
    if 'et_pb_text' in classes or 'et_pb_code' in classes:
        inner = m.select_one('.et_pb_text_inner, .et_pb_code_inner') or m
        for f in inner.select('form'):
            if f.get('id', '').startswith('gform_'):
                out.append(gravity_form(f, pg, page))
        # text around the form
        copy = inner.__copy__()
        for x in copy.select('.gform_wrapper, .gform_confirmation_wrapper, script, style, iframe, form'): x.decompose()
        for x in copy.select('.gform_heading'): x.decompose()
        t = clean(copy, pg, al)
        if t: out.insert(0, {'t': 'text', 'html': t})
        for fr in inner.select('iframe'):
            v = video_block(fr.get('src') or fr.get('data-src'))
            if v: out.append(v)
            elif fr.get('src') and 'gform_ajax' not in (fr.get('name') or '') and fr.get('src') != 'about:blank':
                LEFT_OUT.append((page, 'embedded frame %s' % fr.get('src'), 'not a video; review by hand'))
        for im in inner.select('img'):
            s = media(im.get('src'))
            if s: out.append({'t': 'image', 'src': s, 'alt': im.get('alt') or ''})
        return out
    if 'et_pb_heading' in classes:
        h = m.select_one('h1,h2,h3,h4,h5,h6')
        if h:
            wrap = BeautifulSoup('<div></div>', 'html.parser').div
            hc = h.__copy__()
            a = h.find_parent('a')
            if a and a.get('href') and not hc.find('a'):   # Divi puts the heading's link around it: keep it inside
                link = BeautifulSoup('<a></a>', 'html.parser').a
                link['href'] = a['href']
                for ch in list(hc.contents): link.append(ch)
                hc.append(link)
            wrap.append(hc)
            t = clean(wrap, pg, al)
            if t: out.append({'t': 'text', 'html': t})
        return out
    if 'et_pb_image' in classes:
        im = m.select_one('img')
        if not im: return out
        s = media(im.get('src'))
        if not s: return out
        b = {'t': 'image', 'src': s, 'alt': (im.get('alt') or '').strip()}
        a = m.select_one('a')
        if a and a.get('href') and a.get('href') != '#' and 'et_pb_lightbox_image' not in ' '.join(a.get('class') or []):
            b['link'] = new_url(a['href'])
        out.append(b)
        return out
    if 'et_pb_button_module_wrapper' in classes or ('et_pb_button' in classes and m.name == 'a'):
        a = m if m.name == 'a' else m.select_one('a.et_pb_button')
        if a:
            href = new_url(a.get('href'))
            if not href or href == '#':
                LEFT_OUT.append((page, 'button "%s"' % a.get_text(strip=True), 'it linked nowhere (#)'))
            else:
                b = {'t': 'button', 'text': a.get_text(' ', strip=True), 'url': href, 'align': al or 'center'}
                k = [c for c in a.get('class') or [] if re.fullmatch(r'et_pb_button_\d+', c)]
                img, _ = styles.bg('.' + k[0]) if k else (None, None)
                if img and media(img): b['image'] = media(img)
                out.append(b)
        return out
    if 'et_pb_gallery' in classes:
        pics = []
        for it in m.select('.et_pb_gallery_item'):
            a = it.select_one('a'); im = it.select_one('img')
            s = media((a.get('href') if a else None) or (im.get('src') if im else None))
            if s: pics.append({'src': s, 'alt': (im.get('alt') if im else '') or ''})
        if pics: out.append({'t': 'gallery', 'images': pics, 'columns': 4 if len(pics) >= 8 else 3})
        return out
    if 'et_pb_blurb' in classes:
        im = m.select_one('.et_pb_main_blurb_image img')
        if im:
            s = media(im.get('src'))
            if s: out.append({'t': 'image', 'src': s, 'alt': im.get('alt') or ''})
        title = m.select_one('.et_pb_module_header')
        body = m.select_one('.et_pb_blurb_description')
        h = ''
        if title and title.get_text(strip=True):
            wrap = BeautifulSoup('<div><h3></h3></div>', 'html.parser').div
            wrap.h3.string = title.get_text(' ', strip=True)
            a = title.select_one('a')
            h += clean(wrap, pg, al)
        if body: h += clean(body, pg, al)
        if h: out.append({'t': 'text', 'html': h})
        return out
    if 'et_pb_contact_form_container' in classes:
        out.append(divi_form(m, page))
        return out
    if 'et_pb_divider' in classes:
        out.append({'t': 'line'})
        return out
    if 'et_pb_countdown_timer' in classes:
        ts = m.get('data-end-timestamp')
        title = m.select_one('.title')
        if ts:
            when = datetime.fromtimestamp(int(ts), timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
            out.append({'t': 'countdown', 'title': title.get_text(strip=True) if title else '', 'until': when})
        return out
    if 'et_pb_circle_counter' in classes or 'et_pb_number_counter' in classes:
        num = m.select_one('[data-number-value]')
        v = num.get('data-number-value') if num else ''
        title = m.select_one('h3, h4, .title')
        pct = '%' if m.select_one('.percent-sign') else ''
        out.append({'t': 'stat', 'number': v, 'suffix': pct, 'label': title.get_text(' ', strip=True) if title else ''})
        return out
    if 'et_pb_slider' in classes:
        for sl in m.select('.et_pb_slide'):
            h = ''
            t = sl.select_one('.et_pb_slide_title')
            if t:
                wrap = BeautifulSoup('<div><h2></h2></div>', 'html.parser').div
                a = t.select_one('a')
                if a and a.get('href'):
                    wrap.h2.append(BeautifulSoup('<a href="%s">%s</a>' % (html.escape(a['href']), html.escape(a.get_text(' ', strip=True))), 'html.parser'))
                else:
                    wrap.h2.string = t.get_text(' ', strip=True)
                h += clean(wrap, pg, 'center')
            c = sl.select_one('.et_pb_slide_content')
            if c: h += clean(c, pg, 'center')
            if h: out.append({'t': 'text', 'html': h})
            b = sl.select_one('a.et_pb_more_button')
            if b:
                href = new_url(b.get('href'))
                if href and href != '#': out.append({'t': 'button', 'text': b.get_text(strip=True), 'url': href})
                else: LEFT_OUT.append((page, 'slider button "%s"' % b.get_text(strip=True), 'it linked nowhere (#)'))
            bg = styles.slide_bg(sl)
            if bg: out.append({'t': 'image', 'src': bg, 'alt': ''})
        return out
    if 'et_pb_posts' in classes:
        return [{'t': 'posts'}]
    if 'et_pb_video' in classes:
        fr = m.select_one('iframe')
        v = video_block(fr.get('src') if fr else None)
        if v: out.append(v)
        return out
    LEFT_OUT.append((page, 'Divi module %s' % cls.split()[1] if len(cls.split()) > 1 else cls, 'unknown module'))
    return out


def video_block(src):
    if not src: return None
    m = re.search(r'(?:youtube(?:-nocookie)?\.com/(?:embed/|watch\?v=)|youtu\.be/)([\w-]{11})', src)
    if m: return {'t': 'video', 'id': m.group(1)}
    m = re.search(r'vimeo\.com/(?:video/)?(\d+)', src)
    if m: return {'t': 'video', 'id': m.group(1), 'provider': 'vimeo'}
    return None


# ---------------------------------------------------------------- section styles from the page's inline CSS
class Styles:
    def __init__(self, soup):
        css = '\n'.join(s.get_text() for s in soup.select('style'))
        # Divi keeps each page's own styles in cached files under /wp-content/et-cache/
        for l in soup.select('link[href*="/et-cache/"]'):
            path = urllib.parse.urlparse(l['href']).path
            if not path.endswith('.css'): continue
            f = os.path.join(AUDIT, 'source', 'css', 'ywamsantacruz.com', path.lstrip('/'))
            if not os.path.isfile(f):
                got = fetch(path)
                if not got: continue
                os.makedirs(os.path.dirname(f), exist_ok=True)
                shutil.copyfile(got, f)
            css += '\n' + open(f, encoding='utf-8', errors='replace').read()
        # leave out phone and tablet overrides: the first (desktop) rule wins
        self.css = re.sub(r'@media[^{]*\{(?:[^{}]*\{[^}]*\})*[^{}]*\}', '', css)

    def rule(self, sel):
        out = ''
        for m in re.finditer(r'([^{}]*)\{([^{}]*)\}', self.css):
            sels = [x.strip() for x in m.group(1).split(',')]
            pat = re.escape(sel) + r'(?![\w-])'
            if any(re.search(pat, x.split()[-1]) and ':' not in x and '>' not in x for x in sels if x): out += m.group(2) + ';'
        return out

    def bg(self, sel):
        r = self.rule(sel)
        img = None
        for u in re.findall(r'url\(\s*["\']?([^"\')]+)["\']?\s*\)', r):
            if '/wp-content/uploads/' in u: img = u
        col = re.findall(r'background-color:\s*([^;!]+)', r)
        return img, (col[-1].strip().lower() if col else None)

    def slide_bg(self, sl):
        k = [c for c in sl.get('class') or [] if re.fullmatch(r'et_pb_slide_\d+', c)]
        if not k: return ''
        img, _ = self.bg('.' + k[0])
        return media(img) if img else ''


def tone(color):
    """Map an old background colour to one of the new design's section tones."""
    if not color or color in ('rgba(0,0,0,0)', 'transparent', '#ffffff', '#fff'): return None
    m = re.match(r'#([0-9a-f]{6})', color)
    if m:
        r, g, b = (int(m.group(1)[i:i + 2], 16) for i in (0, 2, 4))
    else:
        m = re.match(r'rgba?\(([\d.]+),([\d.]+),([\d.]+)', color.replace(' ', ''))
        if not m: return None
        r, g, b = (float(x) for x in m.groups())
    lum = (0.299 * r + 0.587 * g + 0.114 * b)
    if lum < 70: return 'dark'
    if g > r and g > b: return 'sage'
    if b > r and lum > 120: return 'sea'
    if r > 200 and g > 200 and b < 200: return 'sand'
    if r > g and lum < 140: return 'clay'
    return 'sand'


# ---------------------------------------------------------------- pages
def is_shared_contact(sec):
    t = sec.get_text(' ', strip=True)
    return 'Have questions?' in t and 'Website by' in t


def import_page(path, src_html, wp_entry=None):
    soup = BeautifulSoup(src_html, 'html.parser')
    styles = Styles(soup)
    root = soup.select_one('.et-l--post') or soup.select_one('.entry-content') or soup.select_one('#main-content')
    pg = Page()
    sections = []
    contact_strip = False
    for i, sec in enumerate(root.select('.et_pb_section')):
        if sec.find_parent(class_='et_pb_section'): continue
        if is_shared_contact(sec):
            contact_strip = True
            continue
        k = [c for c in sec.get('class') or [] if re.fullmatch(r'et_pb_section_\d+', c)]
        img, col = styles.bg('.' + k[0]) if k else (None, None)
        s = {'id': 's%d' % (len(sections) + 1), 'items': []}
        bg = {}
        if img:
            m = media(img)
            if m: bg['src'] = m
        t = tone(col)
        if t: bg['tone'] = t
        if bg: s['background'] = bg
        for row in sec.select('.et_pb_row, .et_pb_fullwidth_section_inner'):
            if row.find_parent(class_='et_pb_row'): continue
            cols = [c for c in row.find_all(class_='et_pb_column', recursive=False)] or [c for c in row.select('.et_pb_column') if c.find_parent(class_='et_pb_row') is row]
            built = []
            for c in cols:
                items = []
                for m in c.find_all(class_='et_pb_module', recursive=True):
                    if m.find_parent(class_='et_pb_module'): continue
                    items += module_blocks(m, pg, path, styles)
                built.append({'span': span_of(c), 'items': items})
            built_nonempty = [b for b in built if b['items']]
            if not built_nonempty: continue
            if len(built) == 1 or len(built_nonempty) == 1:
                s['items'] += built_nonempty[0]['items']
            else:
                s['items'].append({'t': 'row', 'cols': built})
        # fullwidth modules sit straight in the section
        for m in sec.find_all(class_='et_pb_module', recursive=False):
            s['items'] += module_blocks(m, pg, path, styles)
        if s['items']: sections.append(s)
    loose = [f for f in root.select('form[id^=gform_]') if not f.find_parent(class_='et_pb_section')]
    if loose and root.select('.et_pb_section'):
        sections.append({'id': 's%d' % (len(sections) + 1), 'items': [gravity_form(f, pg, path) for f in loose]})
    if not root.select('.et_pb_section'):
        # a page made without Divi: its title, then its text and forms
        items = []
        h = soup.select_one('h1.main_title, h1.entry-title')
        if h:
            wrap = BeautifulSoup('<div><h1></h1></div>', 'html.parser').div
            wrap.h1.string = h.get_text(' ', strip=True)
            items.append({'t': 'text', 'html': clean(wrap, pg, 'center')})
        fake = BeautifulSoup('<div class="et_pb_text"><div class="et_pb_text_inner"></div></div>', 'html.parser').div
        inner = fake.div
        for c in list(root.children): inner.append(c.__copy__() if isinstance(c, Tag) else NavigableString(str(c)))
        items += module_blocks(fake, pg, path, styles)
        if items: sections.append({'id': 's1', 'items': items})
    return sections, contact_strip, soup


def ensure_h1(sections, title=''):
    """Divi pages often show the page name as big paragraph text. Make the first short heading or line of the first
    section the page's h1; if there is none, put the page's own title (from WordPress) above everything."""
    def walk(items):
        for it in items:
            yield it
            for c in it.get('cols') or []: yield from walk(c['items'])
    if any('<h1' in it.get('html', '') for it in walk(sections[0]['items'] if sections else [])): return
    for s in sections[:1]:
        for it in s['items'][:1]:
            if it.get('t') == 'text':
                if '<h1' in it['html']: return
                m = re.match(r'<(p|h2|h3)( class="[^"]*")?>(.{1,80}?)</\1>', it['html'])
                if m and '<' not in m.group(3).replace('<strong>', '').replace('</strong>', ''):
                    it['html'] = '<h1%s>%s</h1>' % (m.group(2) or '', m.group(3)) + it['html'][m.end():]
                    return
    if title:
        for sec in sections:          # the page's own title becomes the one h1; a later big heading becomes an h2
            for it in walk(sec['items']):
                if it.get('t') == 'text': it['html'] = re.sub(r'<(/?)h1\b', r'<\1h2', it['html'])
        sections.insert(0, {'id': 's0', 'items': [{'t': 'text', 'html': '<h1>%s</h1>' % html.escape(title)}]})


def meta(soup, name, prop=False):
    t = soup.find('meta', attrs={('property' if prop else 'name'): name})
    return html.unescape(t.get('content', '')).strip() if t else ''


def file_for(path):
    if path == '/': return 'home.json'
    return path.strip('/').replace('/', '--') + '.json'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--only')
    a = ap.parse_args()
    inv = json.load(open(os.path.join(AUDIT, 'inventory.json')))
    posts = {p['slug']: p for p in json.load(open(os.path.join(AUDIT, 'source', 'api', 'wp-posts.json')))}
    wp_pages = {p['slug']: p for p in json.load(open(os.path.join(AUDIT, 'source', 'api', 'wp-pages.json')))}
    authors = {}
    for p in inv['pages'].values():
        for f in [p.get('final_url') or '']:
            m = re.search(r'/author/([^/]+)/', f)
    os.makedirs(os.path.join(CONTENT, 'pages'), exist_ok=True)
    for u, p in inv['pages'].items():
        path = urllib.parse.urlparse(u).path or '/'
        if p.get('title'): TITLES[MOVES.get(path, path)] = re.sub(r'\s*[-|]\s*YWAM Santa Cruz.*$', '', p['title']).strip()
    done = {}
    blog_posts = []
    for u, p in sorted(inv['pages'].items()):
        path = urllib.parse.urlparse(u).path or '/'
        if path in SKIP or p.get('status') != 200: continue
        if a.only and a.only != path: continue
        local = os.path.join(PAGES_SRC, 'index' if path == '/' else urllib.parse.unquote(path).strip('/').replace(' ', '_'), 'index.html')
        if not os.path.exists(local):
            log('no saved copy of', path); continue
        new_path = MOVES.get(path, path)
        raw = open(local, encoding='utf-8').read()
        sections, contact_strip, soup = import_page(new_path, raw)
        slug = path.strip('/').split('/')[-1]
        post = posts.get(slug) if path.count('/') == 2 else None
        title = html.unescape(soup.title.get_text()) if soup.title else ''
        short = re.sub(r'\s*[-|]\s*YWAM Santa Cruz.*$', '', title).strip() or title
        wp = wp_pages.get(slug) if path != '/' else None
        if wp and short == title: short = html.unescape(wp['title']['rendered'])
        page = {'path': new_path, 'title': short, 'seo_title': title, 'description': meta(soup, 'description') or meta(soup, 'og:description', True)}
        if path == '/1131-2/':
            page['type'] = 'list'
            page['title'] = 'Blogs'
        elif post:
            page['type'] = 'post'
            page['date'] = post['date'][:10]
            au = soup.select_one('.author a, a[rel=author]')
            if au: page['author'] = au.get_text(strip=True)
            page['heading'] = html.unescape(post['title']['rendered'])
            if post.get('excerpt'):
                page['excerpt'] = BeautifulSoup(post['excerpt']['rendered'], 'html.parser').get_text(' ', strip=True)
            # the post template shows the title; drop the copy of it at the top of the imported text
            for sec in sections:
                sec['items'] = [it for it in sec['items'] if not (it.get('t') == 'text' and re.sub(r'<[^>]+>', '', it['html']).strip().lower() == page['heading'].strip().lower())]
            sections[:] = [sec for sec in sections if sec['items']]
            blog_posts.append(page)
        else:
            page['type'] = 'index' if any(s.get('background') for s in sections) else 'page'
        if page['type'] != 'post': ensure_h1(sections, page['title'])
        if not contact_strip: page['contact_strip'] = False
        og = meta(soup, 'og:image', True)
        if og:
            m = media(og)
            if m: page['share_image'] = m
        page['sections'] = sections
        page['source'] = u
        done[new_path] = page
    # the blog index lists the posts, newest first
    if '/blog/' in done:
        lst = done['/blog/']
        lst['sections'] = [s for s in lst['sections'] if not any(i.get('t') == 'posts' for i in s['items'])]
        for s in lst['sections']: s['items'] = [i for i in s['items'] if i.get('t') != 'posts']
        lst['sections'] = [s for s in lst['sections'] if s['items']]
        lst['posts'] = [{'title': bp['heading'], 'url': bp['path'], 'date': bp['date'], 'excerpt': bp.get('excerpt', ''),
                         'image': first_image(bp)} for bp in sorted(blog_posts, key=lambda x: x['date'], reverse=True)]
    for path, page in done.items():
        for s in page['sections']:
            for it in s['items']:
                if it.get('t') == 'posts': it.clear(); it.update({'t': 'spacer', 'size': 0.5})
        json.dump(page, open(os.path.join(CONTENT, 'pages', file_for(path)), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        log('wrote', file_for(path), len(page['sections']), 'sections')
    if not a.only:
        red = [{'from': k, 'to': v} for k, v in MOVES.items() if '%20' not in k and ' ' not in k]
        red += [{'from': '/sustainable%20living/', 'to': '/sustainable-living/'}]
        # WordPress addresses other sites or old emails may link to (Cloudflare redirects these; see docs/CLOUDFLARE.md)
        red += [{'from': '/feed/', 'to': '/feed.xml'}, {'from': '/comments/feed/', 'to': '/feed.xml'}]
        for u, m in sorted(MEDIA.items()):
            pth = urllib.parse.urlparse(urllib.parse.urljoin(OLD + '/', u)).path
            if m and m.endswith('.pdf') and '/wp-content/uploads/' in pth: red.append({'from': pth, 'to': '/' + m})
        json.dump({'redirects': red}, open(os.path.join(CONTENT, 'redirects.json'), 'w'), indent=1)
        write_report(done)


def first_image(page):
    for s in page['sections']:
        for it in s['items']:
            if it.get('t') == 'image': return it['src']
            for c in it.get('cols') or []:
                for x in c['items']:
                    if x.get('t') == 'image': return x['src']
        if s.get('background', {}).get('src'): return s['background']['src']
    return page.get('share_image', '')


def write_report(done):
    L = ['# Import report', '', 'Made by `tools/import_wordpress.py` from the crawl in `audit/`. Run it again only to redo the import: it overwrites `content/pages/`.', '',
         '## Pages', '', '| Old address | New address | Type | Sections | Forms |', '|---|---|---|---|---|']
    for path, p in sorted(done.items()):
        forms = sum(1 for s in p['sections'] for it in s['items'] for x in ([it] + [y for c in it.get('cols') or [] for y in c['items']]) if x.get('t') == 'form')
        old = urllib.parse.urlparse(p['source']).path
        L.append('| `%s` | `%s` | %s | %d | %d |' % (old, path, p['type'], len(p['sections']), forms))
    L += ['', '## Addresses that change', '', '| Old | New | Why |', '|---|---|---|']
    why = {'/1131-2/': 'clearer blog address', '/1131-2/page/2/': 'all posts fit on one page', '/ignite1__trashed/application/': 'the old address has "trashed" in it; /ignite/application/ already redirected there',
           '/hello-world/': "WordPress's sample post, not ministry content", '/worshiptrack/': 'returned 404 on the old site; the MUSIC heading on /dts/ linked to it',
           '/author/lindsay/': 'author archive', '/author/shane/': 'author archive', '/category/uncategorized/': 'category archive',
           '/sustainable%20living/': 'duplicate of /sustainable-living/', '/sustainable living/': 'duplicate of /sustainable-living/'}
    for k, v in MOVES.items(): L.append('| `%s` | `%s` | %s |' % (k, v, why.get(k, '')))
    L += ['', '## Left out or changed', '', '| Page | What | Why |', '|---|---|---|']
    for p, w, y in LEFT_OUT: L.append('| `%s` | %s | %s |' % (p, w.replace('|', '/'), y))
    L += ['', '## Files', '', '%d files copied to `content/uploads/`.' % len([v for v in MEDIA.values() if v])]
    if MISSING_MEDIA:
        L += ['', 'Could not get:', ''] + ['- %s' % m for m in sorted(set(MISSING_MEDIA))]
    open(os.path.join(AUDIT, 'import-report.md'), 'w').write('\n'.join(L) + '\n')


if __name__ == '__main__':
    main()
