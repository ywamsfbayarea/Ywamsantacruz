"""Desktop and phone screenshots of every page in an inventory (old site) or of a list of URLs (new site).

    python3 tools/audit/screenshots.py audit/inventory.json audit/screenshots          # old site
    python3 tools/audit/screenshots.py --base http://localhost:8000 --paths / /about/ --out _shots   # new site

Needs: pip install playwright && playwright install chromium
Saves <out>/desktop/<name>.jpg (1440 wide) and <out>/mobile/<name>.jpg (390 wide), full page, capped at 9000 px tall.
Blog posts beyond the first 8 are skipped to keep the backup small (their HTML is saved in full).
"""
import argparse, json, os, re, sys, urllib.parse
from playwright.sync_api import sync_playwright

ap = argparse.ArgumentParser()
ap.add_argument('inventory', nargs='?')
ap.add_argument('out', nargs='?', default='audit/screenshots')
ap.add_argument('--base')
ap.add_argument('--paths', nargs='*')
ap.add_argument('--out', dest='out2')
ap.add_argument('--all-posts', action='store_true')
a = ap.parse_args()
out = a.out2 or a.out

if a.inventory:
    inv = json.load(open(a.inventory))['pages']
    urls = sorted({p['final_url'] for p in inv.values() if p.get('status') == 200 and p.get('saved_as')
                   and not p.get('duplicate_of')})
    posts = [u for u in urls if re.search(r'/(20\d\d/|blog/.+|post/|news/.+)', urllib.parse.urlparse(u).path)]
    if not a.all_posts:
        urls = [u for u in urls if u not in posts] + posts[:8]
else:
    urls = [a.base.rstrip('/') + p for p in a.paths]


def name(u):
    p = urllib.parse.urlparse(u)
    s = (p.path.strip('/') or 'home') + ('_' + p.query if p.query else '')
    return re.sub(r'[^A-Za-z0-9_-]+', '_', s)[:120]


def shoot(page, u, fn):
    try:
        page.goto(u, wait_until='networkidle', timeout=60000)
    except Exception:
        try: page.goto(u, wait_until='load', timeout=60000)
        except Exception as e: print('  fail', u, e); return
    # scroll through so lazy images load
    page.evaluate("""async () => { for (let y = 0; y < document.body.scrollHeight; y += 600) {
        window.scrollTo(0, y); await new Promise(r => setTimeout(r, 120)); } window.scrollTo(0, 0); }""")
    page.wait_for_timeout(800)
    h = min(page.evaluate('document.documentElement.scrollHeight'), 9000)
    w = page.viewport_size['width']
    page.screenshot(path=fn, type='jpeg', quality=55, clip={'x': 0, 'y': 0, 'width': w, 'height': h}, full_page=True)


with sync_playwright() as p:
    b = p.chromium.launch()
    for kind, vp, mobile in (('desktop', {'width': 1440, 'height': 900}, False),
                             ('mobile', {'width': 390, 'height': 844}, True)):
        os.makedirs(os.path.join(out, kind), exist_ok=True)
        ctx = b.new_context(viewport=vp, is_mobile=mobile, has_touch=mobile, device_scale_factor=1,
                            user_agent=None if not mobile else
                            'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1')
        page = ctx.new_page()
        for u in urls:
            print(kind, u, flush=True)
            shoot(page, u, os.path.join(out, kind, name(u) + '.jpg'))
            page.wait_for_timeout(2500)   # be gentle with the old host's rate limiter
        ctx.close()
    b.close()
print('screenshots:', len(urls), 'pages x 2')
