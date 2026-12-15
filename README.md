# YWAM Santa Cruz website

The website of YWAM Santa Cruz (https://ywamsantacruz.com), rebuilt from WordPress as a fast, secure static site.
It's built from the files in `content/`, published with GitHub Pages behind Cloudflare, and edited by staff in a
simple admin page.

**Status:** complete on staging (https://ywamsfbayarea.github.io/Ywamsantacruz/, hidden from search engines).
**The live domain still shows the old WordPress site.** Nothing changes there until the steps in docs/LAUNCH.md are
approved.

## For staff
Edit the site at `/admin/` (after launch: https://ywamsantacruz.com/admin/). See docs/MAINTENANCE.md, part 1.

## Documents

| Read this | For |
|---|---|
| [docs/LAUNCH.md](docs/LAUNCH.md) | **Production plan**: every step from staging to the live domain, and the approvals checklist |
| [docs/REDESIGN.md](docs/REDESIGN.md) | **2026 redesign**: what changed, what was not built, wording that needs approval, test results |
| [docs/CONTENT-QUESTIONS.md](docs/CONTENT-QUESTIONS.md) | Questions for the office (dates, prices, form recipients, alt text) before launch |
| [docs/MIGRATION-REPORT.md](docs/MIGRATION-REPORT.md) | Page-by-page migration report: what was copied, what changed and why |
| [docs/URL-MAP.md](docs/URL-MAP.md) · [docs/redirects.csv](docs/redirects.csv) | Every old address and where it goes now |
| [docs/CLOUDFLARE.md](docs/CLOUDFLARE.md) | DNS (current records, email preserved), Cloudflare setup: HTTPS, speed, headers, WAF, rate limiting, DNSSEC, cache purge |
| [docs/PERFORMANCE.md](docs/PERFORMANCE.md) | Lighthouse: old site vs new site |
| [docs/TESTING.md](docs/TESTING.md) | Automated checks and their results |
| [docs/SECURITY-AUDIT.md](docs/SECURITY-AUDIT.md) · [SECURITY.md](SECURITY.md) | Security findings and how the site is protected |
| [docs/BACKUP-AND-ROLLBACK.md](docs/BACKUP-AND-ROLLBACK.md) | Backups, restoring, and switching back to WordPress if needed |
| [docs/MAINTENANCE.md](docs/MAINTENANCE.md) | Looking after the site (staff and developer) |
| [docs/COSTS.md](docs/COSTS.md) | Running costs ($0 a month on free plans) |
| [service/README.md](service/README.md) | Setting up the form and admin service (Cloudflare Worker + Resend) |
| [audit/](audit/) | Snapshot of the old site: inventory, DNS lookup, screenshots, import log |

## How it works
```
content/*.json, content/uploads/ ──build.py──> _site/ ──GitHub Pages──> Cloudflare ──> visitors
/admin/ ──> service/ (Cloudflare Worker): sign-in, approvals, saves to this repository; form emails via Resend
```
- No WordPress, PHP or database on the public site. No JavaScript libraries. Python 3.12 and Pillow at build time.
- Forms are emailed to the office and not stored. Donations go to Click & Pledge's own pages.
- Every push runs the tests; `main` is published by the **Build site** workflow (and every night, so finished school
  sessions drop off by themselves).

## Quick start (developers)
```
pip install -r requirements.txt
python3 build.py                     # → _site/   (BASE=/ INDEXING=1 for a production-like build)
cd _site && python3 -m http.server 8000
python3 tools/check_site.py && python3 tools/check_links.py && python3 tools/url_map.py
node tools/test_browser.mjs          # needs Playwright
cd service && npm ci && npm test
```
Secrets never go in this repository: see `service/.dev.vars.example` for the names, SECURITY.md for where they live.

## Licence
Code: MIT. Content (words, photos, logos, documents): all rights reserved by YWAM Santa Cruz. See LICENSE and NOTICE.md.
