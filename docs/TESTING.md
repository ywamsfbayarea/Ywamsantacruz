# Testing

Every push and pull request runs the **Test** workflow (`.github/workflows/test.yml`). A change that fails any check
below should not be published. Today staging deploys from the working branch; at launch, **Build site** deploys only from
`main`, and the `main` ruleset (SECURITY.md) requires Test to pass before anything is merged (docs/LAUNCH.md).

## The automatic checks

| Check | Command | What it proves | Last result (Dec 15 2026) |
|---|---|---|---|
| Build | `python3 build.py` | every content file is valid and builds | 31 pages + 404 page, 0 errors |
| Page check | `python3 tools/check_site.py` | each page has a title, description, canonical link, valid structured data, alt on every photo, one h1, no `http://` files, and is in the sitemap | 32 pages, 0 errors, 0 warnings |
| Link check | `python3 tools/check_links.py` | every internal link, photo, script and font points to a file that exists (also under the staging address `/Ywamsantacruz/`) | 0 missing |
| Old addresses | `python3 tools/url_map.py` | every address of the old WordPress site leads to a real page (writes docs/URL-MAP.md) | 43 addresses, 0 problems |
| Browser test | `node tools/test_browser.mjs` | see below | **Chromium 89/89, WebKit (Safari) 89/89** (includes 11 checks of the redesign features, see [REDESIGN.md](REDESIGN.md)) |
| Form & admin service | `cd service && npm test` | 92 checks: sign-in, roles and approvals, publishing, creating pages without overwriting, photo uploads, password reset, lock-out, history/restore, audit log, and every form rule (Turnstile, honeypot, CORS, size limits, rate limit, nothing stored, email failures reported honestly) | 92 passed |
| Packages | `npm audit --audit-level=high` | no known vulnerable package in the service's tools | 0 high |
| Secrets | `git grep` for key patterns | no API key, token or private key is committed | none found |
| Code scanning | CodeQL (weekly + pull requests) | common security mistakes in the JavaScript and Python | see Security → Code scanning |

### Browser test (`tools/test_browser.mjs`)
Runs the built site in a real browser, on a phone screen (390 px) and a desktop screen (1366 px). Nothing leaves
the test machine: the form service is faked inside the browser, and payment pages are never opened.

- **All 29 pages, both screen sizes**: loads with no script errors and no missing files; exactly one main heading;
  every photo has alt text (or is marked decorative); nothing makes the page scroll sideways; a title.
- **Menus**: the phone menu opens, keeps keyboard focus inside, closes with Escape and returns focus; the desktop
  dropdowns work with Enter, the arrow keys and Escape; Apply Now and Give are in the phone menu.
- **Giving**: the header Give button and the Donate page's Give button point to exactly the same addresses as on the
  old site; no page has card-number fields.
- **Forms**: the Apply form shows one step at a time with a step counter; pressing Next with empty required answers
  stops, explains and marks the fields, and moves focus to the first one; every field has a label; a contact form
  sends its answers (with the page it came from) and thanks the visitor; when the form service isn't connected the
  visitor is told to email instead (never a false "thank you").
- **Gallery**: the photo viewer opens from the keyboard, moves with the arrow keys, closes with Escape and returns
  focus.
- **Old addresses**: `/1131-2/`, `/ignite1__trashed/application/`, `/sustainable%20living/` and `/worshiptrack/` lead
  to the new pages; an unknown address (`/wp-login.php`) shows the 404 page with helpful links.

The test was checked to fail when it should: changing the expected Give address or the number of Apply steps made
those checks fail.

## Measured by hand
- **Lighthouse** (performance, accessibility, best practices, SEO), old site vs staging, 7 pages on phone and desktop,
  plus 8 pages in the production build: docs/PERFORMANCE.md. All pages 95–100 in performance, 100 accessibility,
  100 best practices; SEO 100 in the production build (staging is deliberately `noindex`).
- **Safari engine on the live staging site**: no sideways scrolling, styles load (home, DTS, Apply, Gallery, Join Us).
- **Content check**: a script compared the words of every old page with the new page (docs/MIGRATION-REPORT.md,
  "Text kept"); every difference is explained there.
- **Admin page, end to end** with the local service (`service/test/dev.mjs`: pretend GitHub and mailbox): first-time
  setup, sign-in, creating a blog post, publishing it, seeing it in the page list, and being stopped from creating a
  second page at the same address. No script errors.
- **Screenshots** of every old page (phone and desktop) are in `audit/screenshots/` for side-by-side review.

## Not tested yet (needs accounts or approval)
| What | Why not yet | When |
|---|---|---|
| A real form email arriving in the office inbox | the form service needs the Cloudflare and Resend accounts | after setup, on staging (below) |
| Turnstile with the real site key | needs the Cloudflare account | same |
| Admin page sign-in on the real service | needs the Cloudflare account and GitHub key | same |
| Cloudflare rules (headers, redirects, WAF, rate limit) | needs the domain on Cloudflare | launch day, docs/LAUNCH.md |
| Firefox | not installed in the build environment | by hand during your review (any recent Firefox) |
| A real donation | **never done in testing** (your instruction); only the links are checked | — |

## How to test forms on staging (after the service is set up)
1. In `service/wrangler.toml`, `ALLOWED_ORIGINS` must include `https://ywamsfbayarea.github.io` while testing on staging
   (remove it after launch).
2. Send every form once with obviously fake data ("TEST — please ignore", `test@example.org`, no real health or
   personal details). Check each arrives at the right address, the reply-to is the test address, and long forms
   arrive complete.
3. Sixth message within 10 minutes from the same computer: the visitor sees "try again in a few minutes".
4. Delete the test emails.

## Run the checks yourself
```
pip install -r requirements.txt
python3 build.py && python3 tools/check_site.py && python3 tools/check_links.py && python3 tools/url_map.py
npm i --no-save playwright && npx playwright install chromium && node tools/test_browser.mjs
cd service && npm ci && npm test
```
