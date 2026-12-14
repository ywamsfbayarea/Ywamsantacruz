# Looking after the website

Two parts: **for staff** (everyday changes, no technical knowledge needed) and **for the developer** (how the site
is built and what to check now and then).

---

## Part 1: for staff

Everything is done at **https://ywamsantacruz.com/admin/** (after launch). Sign in with your email and password.
The admin page has a one-minute tour, a **Help guide**, and **practice mode** where nothing you do changes the site.
Changes appear on the website about 2 minutes after you publish.

| I want to… | Where | Notes |
|---|---|---|
| Fix a word, swap a photo | **Visual editor** → open the page → click the outlined text or photo | Check Phone, Tablet and Desktop before publishing |
| Change a button, add a section, reorder things | **Pages** → the page | Blocks: text, photo, button, columns, gallery, video, form, countdown, numbers |
| Change school dates and prices | **Schools & dates** | Sessions disappear by themselves once they've started. Only publish dates the leadership has confirmed |
| Put a notice at the top of every page | **Announcement & contact** | e.g. "Applications for Summer DTS close May 1". Optional link, and a date after which it hides itself |
| Change the menu, footer, Apply/Give buttons | **Menu & footer** | Needs an administrator's approval for editors |
| Change who gets form emails | **Settings → Form emails** | Administrators only |
| Write a blog post | **Pages → + New page or blog post** → "Blog post" | Title, date, author, a short summary and a photo. It appears on the Blogs page by itself, newest first. Editors' new pages wait for an administrator |
| Add a new page | **Pages → + New page or blog post** → "Page", then **Menu & footer** to link it | The address can't be changed later, so choose it carefully |
| Undo a mistake | the page → **History** → pick a version → Restore | Every published version is kept |
| Add a person | **People** → Invite | Administrator, editor or contributor (contributors' changes wait for approval) |

**Good habits**
- **Photos**: JPG or PNG, any size (the site makes small copies itself). Always fill in "Describe the photo…" (one
  sentence: what's in it), for blind visitors and Google. Only use photos you have permission to use, and ask before
  showing children's faces.
- **Dates and prices** change only with leadership's OK. Write them the same way everywhere (e.g. "June 19 – Nov 20, 2027").
- **Never put private information on the site**: no applicant names, health details, home addresses or phone numbers
  of individuals, and no donor information.
- **Give buttons** must keep pointing to Click & Pledge. Don't change the giving links without leadership's approval.
- Form messages arrive by email and aren't kept by the website. Keep applications in the office mailbox only, and
  delete them when they're no longer needed.

**Something looks wrong?** Restore the previous version (History), then tell the developer. The site can't "go down"
because of a content edit: if a change can't be built, the previous version simply stays online.

---

## Part 2: for the developer

### How it fits together
```
content/*.json + content/uploads/  ──build.py──>  _site/ (plain HTML, CSS, JS, photos)  ──GitHub Pages──>  Cloudflare ──> visitors
admin page (/admin/) ──> service/ (Cloudflare Worker: sign-in, approvals, commits to GitHub; form emails via Resend)
```

| Path | What |
|---|---|
| `content/pages/*.json` | one file per page (`home.json` = `/`, `a--b.json` = `/a/b/`) |
| `content/settings.json` | menu, footer, header buttons, contact details, form email, Turnstile key, 404 text |
| `content/schools.json` | schools and sessions (dates, costs) |
| `content/redirects.json` | old addresses → new (edit by hand; then run `python3 tools/redirects_csv.py` for Cloudflare) |
| `content/uploads/` | photos and PDFs (originals; resized copies are made at build time) |
| `build.py` | the generator: no framework, Python 3.12 + Pillow |
| `assets/` | `site.css`, `site.js`, fonts (Bayon, Sen; OFL licence), icons |
| `admin/` | the admin page (static; talks to `service/`) |
| `service/` | Cloudflare Worker + D1 database (accounts, approvals, form rate limit); `service/README.md` |
| `tools/` | checks (`check_site.py`, `check_links.py`, `url_map.py`, `test_browser.mjs`), the WordPress importer, audit scripts |
| `audit/` | public snapshot of the old WordPress site (pages, inventory, screenshots); never add private data here |
| `.github/workflows/` | Build site (deploy), Test, Deploy admin service, CodeQL, Audit old site (manual only) |

### Everyday commands
```
pip install -r requirements.txt
python3 build.py                                   # builds _site/ (BASE=/ INDEXING=1 for a production-like build)
cd _site && python3 -m http.server 8000            # look at it on http://localhost:8000
python3 tools/check_site.py && python3 tools/check_links.py && python3 tools/url_map.py
node tools/test_browser.mjs                        # needs Playwright (docs/TESTING.md)
cd service && npm ci && npm test
```
Change code on a branch, open a pull request, let **Test** pass, merge to `main`. **Build site** publishes `main`
(and purges Cloudflare's cache once that is set up). It also runs every night at 1:17 am so finished sessions drop
off the pages.

### Rules for changes
- Keep the site dependency-free: no JavaScript frameworks or CDNs. New third-party scripts need an update to the
  Content-Security-Policy (`csp()` in build.py) and should be rare.
- Never commit keys, `.dev.vars`, backups, form submissions or any personal data. The Test workflow blocks key patterns,
  but it can't recognise personal data: check before committing.
- Ministry information (dates, prices, giving instructions) changes only with leadership's approval.
- Accessibility: one h1 per page, headings in order, alt text, labels on every form field, keyboard-usable controls.
  `check_site.py` and the browser test catch most mistakes.

### Regular jobs
| When | What |
|---|---|
| Every month | Look at Dependabot pull requests (GitHub Actions, Pillow, the service's tools) and merge them when Test passes. Look at Security → Code scanning |
| Every 3 months | Lighthouse on the home, Apply and Gallery pages (docs/PERFORMANCE.md). Check the form inbox gets messages (send one test). Check the Cloudflare dashboard for blocked traffic and errors |
| Every year | Replace the GitHub key used by the service (service/README.md step 3) before it expires. Check the domain renewal at Rebel.com (expires 2027-07-27). Review who has access (GitHub organisation, Cloudflare, Resend, admin People). Update the dates in docs if anything moved |
| Before each school season | Office updates Schools & dates and the pages that mention dates |

### Common problems
| Symptom | Likely cause | Fix |
|---|---|---|
| A change doesn't appear | Build failed or still running | Actions → Build site → read the red step. The old version stays live meanwhile |
| Changes appear without the new photos/styles | Browser or Cloudflare cache | Wait 2 minutes; the deploy purges Cloudflare; hard-refresh |
| Forms say "please email us instead" | Service address missing, RESEND_KEY not set, or no form email | Admin → Settings → Form emails; Cloudflare → Worker → Settings → secrets |
| Forms say "complete the I'm not a robot check" for everyone | Turnstile site key / secret mismatch, or the hostname not added in Turnstile | Cloudflare → Turnstile → the site → hostnames |
| Admin sign-in fails for everyone | GitHub key expired or service down | Replace `GITHUB_TOKEN` (service/README.md); Cloudflare → Workers → logs |
| Certificate warning | GitHub's certificate couldn't renew through the proxy | docs/CLOUDFLARE.md step 5, last point |
| Email stops | Someone changed MX/SPF | Compare with the DNS export; docs/CLOUDFLARE.md table |

Backups and restoring: docs/BACKUP-AND-ROLLBACK.md. Security: SECURITY.md. Costs: docs/COSTS.md.
