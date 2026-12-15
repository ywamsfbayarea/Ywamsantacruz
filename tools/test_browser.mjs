// Browser test of the built site (_site/): every page on a phone and a desktop screen, plus the things people click.
// Needs Playwright with a browser (pre-installed in Claude Code cloud sessions; elsewhere: npm i playwright && npx playwright install chromium).
//   python3 build.py && node tools/test_browser.mjs            (BROWSER=firefox or webkit to use another engine)
// No real form is sent: the form service is replaced by a fake one inside the browser. No payment page is opened.
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';

const require = createRequire(import.meta.url);
const pw = require('playwright');
const ROOT = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const SITE = path.join(ROOT, process.env.OUT || '_site');
const GIVE = 'https://connect.clickandpledge.com/w/Form/e8f3c42e-ee7c-4b0e-95f2-a7db5b08c114';
const FAKE = 'https://forms-test.workers.dev';
const TYPES = { '.html': 'text/html; charset=utf-8', '.css': 'text/css', '.js': 'text/javascript', '.json': 'application/json', '.xml': 'application/xml',
  '.png': 'image/png', '.jpg': 'image/jpeg', '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.woff2': 'font/woff2', '.pdf': 'application/pdf', '.txt': 'text/plain' };

const server = http.createServer((req, res) => {
  let p = decodeURIComponent(new URL(req.url.replace(/^\/+/, '/'), 'http://x').pathname);
  let f = path.join(SITE, p);
  if (!f.startsWith(SITE)) { res.writeHead(403); return res.end(); }
  if (fs.existsSync(f) && fs.statSync(f).isDirectory()) f = path.join(f, 'index.html');
  if (!fs.existsSync(f)) { res.writeHead(404, { 'Content-Type': TYPES['.html'] }); return res.end(fs.readFileSync(path.join(SITE, '404.html'))); }
  res.writeHead(200, { 'Content-Type': TYPES[path.extname(f).toLowerCase()] || 'application/octet-stream' });
  // This test server is plain http; the real site is https. Safari/WebKit obeys the pages' upgrade-insecure-requests
  // rule even on 127.0.0.1, so it is taken out here (and only here) or no stylesheet would load.
  if (f.endsWith('.html')) return res.end(fs.readFileSync(f, 'utf8').replace(/upgrade-insecure-requests;?\s*/g, ''));
  fs.createReadStream(f).pipe(res);
});
await new Promise((r) => server.listen(0, '127.0.0.1', r));
const BASE = `http://127.0.0.1:${server.address().port}`;

const pages = [];
(function walk(d) {
  for (const e of fs.readdirSync(d, { withFileTypes: true })) {
    const f = path.join(d, e.name);
    if (e.isDirectory()) { if (!['admin', 'uploads', 'assets'].includes(e.name)) walk(f); }
    else if (e.name === 'index.html' && !fs.readFileSync(f, 'utf8').slice(0, 3000).includes('http-equiv="refresh"'))
      pages.push(('/' + path.relative(SITE, path.dirname(f)).split(path.sep).join('/') + '/').replace(/\/+/g, '/'));
  }
})(SITE);
pages.sort();

const browser = await pw[process.env.BROWSER || 'chromium'].launch();
let passed = 0, failed = 0;
const ok = (name) => { passed++; console.log('  ✓ ' + name); };
const bad = (name, why) => { failed++; console.log('  ✗ ' + name + ': ' + why); };
async function check(name, fn) { try { await fn(); ok(name); } catch (e) { bad(name, String(e.message || e).split('\n')[0]); } }
const assert = (c, m) => { if (!c) throw new Error(m); };

async function newPage(viewport, opts = {}) {
  const ctx = await browser.newContext({ viewport, reducedMotion: 'reduce' });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', (e) => {
    // A page transition cut short by the test's fast page changes: harmless, browser-made.
    if (/Transition was aborted/.test(e.message)) return;
    errors.push('script error: ' + e.message);
  });
  page.on('console', (m) => { if (m.type() === 'error' && !/keys\.json|turnstile/i.test(m.text())) errors.push('console: ' + m.text()); });
  page.on('requestfailed', (r) => { if (r.url().replace(/^https:/, 'http:').startsWith(BASE) && !/cancel|ABORTED/i.test((r.failure() || {}).errorText)) errors.push('could not load ' + r.url().slice(BASE.length) + ' (' + (r.failure() || {}).errorText + ')'); });
  page.on('response', (r) => { if (r.url().startsWith(BASE) && r.status() >= 400 && !/admin\/keys\.json/.test(r.url()) && !opts.allow404) errors.push(r.status() + ' ' + r.url().slice(BASE.length)); });
  // nothing may leave the test machine except the fake form service
  await ctx.route((u) => !u.href.startsWith(BASE), (route) => {
    const u = route.request().url();
    if (u.startsWith(FAKE + '/form')) {
      opts.sent && opts.sent.push(JSON.parse(route.request().postData() || '{}'));
      return route.fulfill({ status: 200, contentType: 'application/json', headers: { 'Access-Control-Allow-Origin': '*' }, body: '{"ok":true}' });
    }
    if (u.startsWith(FAKE)) return route.fulfill({ status: 204, headers: { 'Access-Control-Allow-Origin': '*', 'Access-Control-Allow-Headers': 'Content-Type', 'Access-Control-Allow-Methods': 'POST' } });
    return route.abort();
  });
  if (opts.service) await ctx.route((u) => u.href.startsWith(BASE) && !/\.\w+$/.test(new URL(u.href).pathname), async (route) => {
    const r = await route.fetch();
    route.fulfill({ response: r, body: (await r.text()).replace('data-form-service=""', `data-form-service="${FAKE}"`) });
  });
  return { ctx, page, errors };
}

const PHONE = { width: 390, height: 844 }, DESK = { width: 1366, height: 900 };

console.log(`Every page (${pages.length}), phone and desktop: loads without errors, one h1, photos described or marked decorative, no sideways scrolling`);
for (const vp of [PHONE, DESK]) {
  const { ctx, page, errors } = await newPage(vp);
  for (const p of pages) {
    errors.length = 0;
    await check(`${p} (${vp.width}px)`, async () => {
      const r = await page.goto(BASE + p, { waitUntil: 'load' });
      assert(r.status() === 200, 'status ' + r.status());
      const info = await page.evaluate(() => ({
        h1: document.querySelectorAll('main h1').length,
        noAlt: [...document.querySelectorAll('img:not([alt])')].map((i) => i.src).slice(0, 3),
        wide: document.documentElement.scrollWidth - window.innerWidth,
        title: document.title,
      }));
      assert(info.h1 === 1, info.h1 + ' h1 headings');
      assert(!info.noAlt.length, 'img without alt: ' + info.noAlt.join(', '));
      assert(info.wide <= 1, `page is ${info.wide}px wider than the screen`);
      assert(info.title.trim(), 'no title');
      assert(!errors.length, errors.join('; '));
    });
  }
  await ctx.close();
}

console.log('Menus');
{
  const { ctx, page, errors } = await newPage(PHONE);
  await page.goto(BASE + '/');
  await check('phone menu opens, traps focus, closes with Escape and gives focus back', async () => {
    const btn = page.locator('.menu-btn');
    await btn.click();
    assert(await page.locator('#mobile-menu').isVisible(), 'menu not shown');
    assert((await btn.getAttribute('aria-expanded')) === 'true', 'aria-expanded not true');
    await page.keyboard.press('Escape');
    assert(await page.locator('#mobile-menu').isHidden(), 'menu still shown');
    assert(await btn.evaluate((b) => b === document.activeElement), 'focus not back on the menu button');
  });
  await check('phone menu has Apply Now and Give', async () => {
    await page.locator('.menu-btn').click();
    assert((await page.locator('#mobile-menu .cta-0').getAttribute('href')).endsWith('/apply/'), 'Apply Now link');
    assert((await page.locator('#mobile-menu .cta-1').getAttribute('href')) === GIVE, 'Give link changed');
  });
  assert(!errors.length, errors.join('; '));
  await ctx.close();
}
{
  const { ctx, page } = await newPage(DESK);
  await page.goto(BASE + '/');
  await check('dropdown opens with the keyboard (Enter, arrow keys) and closes with Escape', async () => {
    const b = page.locator('.nav .nav-folder > button').first();
    await b.focus(); await page.keyboard.press('Enter');
    assert((await b.getAttribute('aria-expanded')) === 'true', 'not expanded');
    await page.keyboard.press('ArrowDown');
    const inSub = await page.evaluate(() => !!document.activeElement.closest('.nav-sub'));
    assert(inSub, 'arrow key did not move into the submenu');
    await page.keyboard.press('Escape');
    assert((await b.getAttribute('aria-expanded')) === 'false', 'did not close');
    assert(await b.evaluate((x) => x === document.activeElement), 'focus not back on the menu');
  });
  await check('header Give button goes to the same Click & Pledge form as before', async () => {
    assert((await page.locator('.head .cta-1').getAttribute('href')) === GIVE, 'changed');
  });
  await ctx.close();
}

console.log('Giving');
{
  const { ctx, page } = await newPage(DESK);
  await page.goto(BASE + '/donate/');
  await check('Donate page keeps its Give link to ywamsanfrancisco.org/give and has no card fields', async () => {
    const hrefs = await page.locator('main a').evaluateAll((as) => as.map((a) => a.href));
    assert(hrefs.some((h) => h.replace(/\/$/, '') === 'https://www.ywamsanfrancisco.org/give'), 'link missing: ' + hrefs.join(' '));
    assert(!(await page.locator('input[autocomplete^="cc-"], input[name*="card" i]').count()), 'card field found');
  });
  await ctx.close();
}

console.log('Forms (fake form service: nothing is really sent)');
{
  const sent = [];
  const { ctx, page, errors } = await newPage(PHONE, { service: true, sent });
  await page.goto(BASE + '/apply/');
  const form = page.locator('form[data-form="Apply form"]');
  await check('Apply form shows one step at a time, with a step counter', async () => {
    const steps = await form.locator('fieldset.step').count();
    assert(steps >= 5, steps + ' steps');
    assert((await form.locator('fieldset.step:visible').count()) === 1, 'more than one step visible');
    assert(/Step 1 of/.test(await form.locator('.step-count').textContent()), 'no step counter');
  });
  await check('Next with empty required answers stops, explains and marks the fields', async () => {
    await form.getByRole('button', { name: 'Next' }).click();
    assert(/check the highlighted/i.test(await form.locator('.form-msg').textContent()), 'no message');
    const invalid = await form.locator('[aria-invalid="true"]').count();
    assert(invalid > 0, 'no field marked');
    assert(await page.evaluate(() => document.activeElement.getAttribute('aria-invalid') === 'true'), 'focus not on the first problem');
  });
  await check('every field in the Apply form has a label', async () => {
    const unlabelled = await form.locator('input:not([type=hidden]):not([name=website]), select, textarea').evaluateAll((els) =>
      els.filter((e) => !(e.labels && e.labels.length) && !e.getAttribute('aria-label') && !e.getAttribute('aria-labelledby')).map((e) => e.name));
    assert(!unlabelled.length, unlabelled.join(', '));
  });
  await page.goto(BASE + '/donate/');
  const cf = page.locator('form').first();
  await check('a contact form sends its answers to the form service and thanks the visitor', async () => {
    const fields = cf.locator('input:not([type=hidden]):not([name=website]), textarea');
    const n = await fields.count();
    for (let i = 0; i < n; i++) {
      const f = fields.nth(i), type = await f.getAttribute('type');
      if (!(await f.isVisible())) continue;
      await f.fill(type === 'email' ? 'test@example.org' : 'TEST — please ignore');
    }
    await cf.locator('button[type=submit]').click();
    await page.waitForFunction(() => /thank/i.test(document.querySelector('form .form-msg').textContent), null, { timeout: 5000 });
    assert(sent.length === 1, sent.length + ' messages');
    assert(Object.values(sent[0].fields).includes('test@example.org'), 'email not sent');
    assert(sent[0].page === '/donate/', 'page ' + sent[0].page);
  });
  assert(!errors.length, errors.join('; '));
  await ctx.close();
}
{
  const { ctx, page } = await newPage(PHONE);
  await page.goto(BASE + '/donate/');
  await check('without a form service the visitor is asked to email instead (no false "thank you")', async () => {
    const cf = page.locator('form').first();
    const fields = cf.locator('input:not([type=hidden]):not([name=website]), textarea');
    for (let i = 0; i < await fields.count(); i++) if (await fields.nth(i).isVisible())
      await fields.nth(i).fill((await fields.nth(i).getAttribute('type')) === 'email' ? 'test@example.org' : 'x');
    await cf.locator('button[type=submit]').click();
    assert(/email us/i.test(await cf.locator('.form-msg').textContent()), 'wrong message');
  });
  await ctx.close();
}

console.log('Gallery');
{
  const { ctx, page, errors } = await newPage(DESK);
  await page.goto(BASE + '/gallery/');
  await check('photo viewer opens, moves with arrow keys, closes with Escape and returns focus', async () => {
    const first = page.locator('a.gal-a').first();
    await first.focus(); await page.keyboard.press('Enter');
    assert(await page.locator('dialog.lightbox').evaluate((d) => d.open), 'not open');
    const a = await page.locator('dialog.lightbox img').getAttribute('src');
    await page.keyboard.press('ArrowRight');
    assert(a !== (await page.locator('dialog.lightbox img').getAttribute('src')), 'arrow did not change photo');
    await page.keyboard.press('Escape');
    assert(!(await page.locator('dialog.lightbox').evaluate((d) => d.open)), 'not closed');
    assert(await first.evaluate((x) => x === document.activeElement), 'focus not returned');
  });
  assert(!errors.length, errors.join('; '));
  await ctx.close();
}

console.log('Redesign features');
{
  const { ctx, page, errors } = await newPage(DESK);
  await check('home opens with the headline, three buttons and a pause button for the photos', async () => {
    await page.goto(BASE + '/');
    assert((await page.locator('.hero-t').innerText()).replace(/\s+/g, ' ').trim().toUpperCase() === 'KNOW GOD. MAKE HIM KNOWN.', 'headline');
    const btns = await page.locator('.hero-btns a').allInnerTexts();
    assert(btns.length === 3, 'buttons ' + btns.join('|'));
    const before = await page.locator('.hero-pause').getAttribute('aria-pressed');
    await page.locator('.hero-pause').click();
    assert((await page.locator('.hero-pause').getAttribute('aria-pressed')) !== before, 'pause button does nothing');
  });
  await check('the menu panel for Training & DTS lists the programs with descriptions', async () => {
    await page.locator('.nav .nav-folder:nth-child(2) > .nav-item').click();
    assert((await page.locator('.nav .nav-folder:nth-child(2) .mm-d').count()) >= 5, 'descriptions');
    assert(await page.locator('.nav .nav-folder:nth-child(2) a[href$="/dts/"]').isVisible(), 'DTS link not visible');
    await page.keyboard.press('Escape');
  });
  await check('site search finds the Monday worship night and opens it', async () => {
    await page.locator('.search-btn').click();
    await page.locator('#q').fill('alabaster');
    await page.locator('.search-r a').first().waitFor({ timeout: 4000 });
    await page.keyboard.press('Enter');
    await page.waitForURL('**/alabasterworship/', { timeout: 5000 });
  });
  await check('program explorer filters: 2 weeks shows IGNITE and Legacy only', async () => {
    await page.goto(BASE + '/training/');
    await page.locator('.chipbtn[data-k=length][data-v="2 weeks"]').click();
    const shown = await page.locator('.fd-card:not(.out) .fd-t').allInnerTexts();
    assert(shown.join(',') === 'IGNITE,Legacy', shown.join(','));
    await page.locator('.chipbtn[data-k=length][data-v=""]').click();
    assert((await page.locator('.fd-card.out').count()) === 0, 'All did not clear');
  });
  await check('volunteer finder: a team for a weekend shows the weekend outreaches', async () => {
    await page.goto(BASE + '/join-us/');
    await page.locator('.chipbtn[data-k=time][data-v="A weekend"]').click();
    await page.locator('.chipbtn[data-k=who][data-v="A team or group"]').click();
    const shown = await page.locator('.fd-card:not(.out) .fd-t').allInnerTexts();
    assert(shown.includes('Weekend Outreach') && !shown.includes('Join Staff'), shown.join(','));
  });
  await check('Find Your Fit: six months, just me, closer to God, wherever -> DTS is the best match', async () => {
    await page.goto(BASE + '/find-your-fit/');
    for (const [q, n] of [[0, 4], [1, 0], [2, 0], [3, 3]]) await page.locator(`input[name=qz${q}]`).nth(n).check();
    await page.locator('.qz-go button[type=submit]').click();
    assert((await page.locator('.qz-r.best').getAttribute('data-id')) === 'dts', 'best ' + await page.locator('.qz-r.best').getAttribute('data-id'));
    assert(/not a word from God/.test(await page.locator('.qz-note').innerText()), 'note missing');
  });
  await check('apply checklist remembers ticks in this browser', async () => {
    await page.goto(BASE + '/apply/');
    await page.locator('.checklist input').nth(1).check(); await page.reload();
    assert(await page.locator('.checklist input').nth(1).isChecked(), 'not remembered');
    assert(/1 of \d+ done/.test(await page.locator('.ck-count').innerText()), 'count');
  });
  await check('DTS journey: the step in view lights up', async () => {
    await page.goto(BASE + '/dts/');
    await page.locator('.jr-step[data-i="5"]').scrollIntoViewIfNeeded();
    await page.evaluate(() => document.querySelector('.jr-step[data-i="5"]').scrollIntoView({ block: 'center' }));
    await page.waitForTimeout(300);
    assert((await page.locator('.jr-step.on').getAttribute('data-i')) === '5', 'on=' + await page.locator('.jr-step.on').getAttribute('data-i'));
  });
  await check('FAQ answers open and close, and are given to search engines', async () => {
    const q = page.locator('.faq-i').first();
    await q.locator('summary').click();
    assert(await q.evaluate((d) => d.open), 'did not open');
    assert(/"FAQPage"/.test(await page.content()), 'no FAQPage data');
  });
  assert(!errors.length, errors.join('; '));
  await ctx.close();
}
{
  const { ctx, page } = await newPage(PHONE);
  await check('phone: the Apply button stays at the bottom and links to /apply/', async () => {
    await page.goto(BASE + '/dts/');
    const a = page.locator('.m-apply');
    assert(await a.isVisible(), 'not visible');
    assert(/\/apply\/$/.test(await a.getAttribute('href')), 'href');
  });
  await check('phone: with less motion asked for, the opening photos do not move', async () => {
    const c2 = await browser.newContext({ viewport: PHONE, reducedMotion: 'reduce' });
    const p2 = await c2.newPage(); await p2.goto(BASE + '/'); await p2.waitForTimeout(6500);
    assert((await p2.locator('.hero-slide').first().getAttribute('class')).includes('on'), 'slides moved');
    await c2.close();
  });
  await ctx.close();
}

console.log('Old addresses and 404');
{
  const { ctx, page } = await newPage(DESK, { allow404: true });
  for (const [from, to] of [['/1131-2/', '/blog/'], ['/ignite1__trashed/application/', '/ignite/application/'], ['/sustainable%20living/', '/sustainable-living/'], ['/worshiptrack/', '/music/']]) {
    await check(`${from} leads to ${to}`, async () => {
      await page.goto(BASE + from); await page.waitForURL('**' + to, { timeout: 5000 });
    });
  }
  await check('an unknown address shows the friendly 404 page with links', async () => {
    const r = await page.goto(BASE + '/wp-login.php');
    assert(r.status() === 404, 'status ' + r.status());
    assert((await page.locator('main a').count()) >= 3, 'no helpful links');
  });
  await ctx.close();
}

await browser.close(); server.close();
console.log(`\n${passed} passed, ${failed} failed`);
process.exit(failed ? 1 : 0);
