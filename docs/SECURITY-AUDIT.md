# Security audit

Two parts: what was found on the **old WordPress site** (December 13–14, 2026; read-only public checks only, no
attacks, no logins), and how the **new site** handles each risk. How the new site is protected day to day is in
SECURITY.md; the Cloudflare settings are in docs/CLOUDFLARE.md.

## 1. Old site (ywamsantacruz.com on WordPress)

| # | Finding | Risk | Fixed by the move? |
|---|---|---|---|
| 1 | **WordPress login page public** (`/wp-login.php` answers 200) and **XML-RPC on** (`/xmlrpc.php`, advertised in every page) | Password guessing, including many guesses per request through XML-RPC | Yes: there is no login on the public site. The admin page uses its own service with lock-out after 8 wrong passwords |
| 2 | **Account names listed publicly**: `/wp-json/wp/v2/users` returns the site's 2 accounts, and `/?author=1` reveals the first user's login name | Half of every login is known to attackers | Yes: no such address on the new site |
| 3 | **Software versions shown** in every page (WordPress 7.1.4, Divi 4.27.5) and `/readme.html` public | Attackers can match known weaknesses to versions | Yes: no WordPress, theme or plugins |
| 4 | **No security headers** (no HSTS, Content-Security-Policy, X-Frame-Options, X-Content-Type-Options, Referrer-Policy, Permissions-Policy) | Clickjacking, script injection impact, downgrade to http | Yes: strict CSP in every page; the rest added by Cloudflare (CLOUDFLARE.md step 7) |
| 5 | **Application answers stored in the WordPress database** (Gravity Forms keeps every entry: health, mental health, criminal history, minors' details) on shared hosting | A single site break-in exposes every applicant | Yes: the new forms email the answers and store nothing (SECURITY.md). **The old entries still exist in WordPress**: export them privately (or confirm they're no longer needed) and delete them before the old host is cancelled (BACKUP-AND-ROLLBACK.md) |
| 6 | **Third-party script on every page** (Click & Pledge loader) | Any compromise of that script runs on every page | Yes: Give buttons now link to Click & Pledge's own page; no third-party script loads (CONTENT-QUESTIONS #27) |
| 7 | **Email authentication incomplete**: SPF lists the old host's mail servers but not Google Workspace, and there is no DMARC record | Others can send email that looks like it comes from @ywamsantacruz.com; real mail may land in spam | **Not by the move.** Recommended fix in CLOUDFLARE.md, "Email security". Needs your approval: it is an email setting |
| 8 | **DNSSEC off** | DNS answers can be forged on some networks | After the move, optional, free (CLOUDFLARE.md step 9, after a week of stable running) |
| 9 | **Plugin and theme updates** needed continuously (Divi, Gravity Forms, WordPress core) | Every missed update is an opening | Yes: nothing to update on the public site; GitHub Dependabot watches the few build tools |
| 10 | A page with "trashed" in its address was still live (`/ignite1__trashed/application/`) | Untidy; old content can linger | The address forwards to `/ignite/application/` |

No signs of compromise (unexpected scripts, spam links or hidden pages) were found in the 38 crawled pages.

## 2. New site

| Area | How it is handled | Checked by |
|---|---|---|
| Server attacks | No server: plain files on GitHub Pages behind Cloudflare. No database, PHP or login on the site | — |
| Script injection | Content-Security-Policy on every page: scripts only from the site itself (plus Turnstile on form pages and analytics if turned on); `object-src 'none'`; `base-uri 'self'`; `form-action` limited | `csp()` in build.py; browser test runs every page with it, no violations |
| Editor content | Rich text is rebuilt from a parsed allow-list; links only to site pages, https, mailto, tel; embedded code needs an administrator's approval | build.py `rich()`; service tests |
| Forms | Turnstile, a hidden trap field, origin check, up to 100 fields of 5,000 characters, 5 per visitor per 10 minutes, every value cleaned (no header injection), nothing stored; visitor IP only as a salted hash for one hour | service tests (forms section) |
| Admin accounts | PBKDF2-SHA256 passwords, 45-minute idle / 12-hour sessions, lock-out after 8 tries, roles and approvals, audit log, reset links single-use | service tests |
| Keys and secrets | Only in GitHub Actions secrets and Cloudflare Worker secrets; never in the repository; the Test workflow fails on anything that looks like a key | Test workflow; `service/.dev.vars.example` shows names only |
| Personal data in the repository | None: no applicant, donor or form data; staff contact details only as already public on the site; `audit/` holds only public pages | review of `content/` and `audit/`; Gravity Forms entries were never accessed |
| Payments | No card fields on the site; Give buttons go to Click & Pledge (PCI-compliant). No real transaction during testing | browser test checks for card fields and exact Give addresses |
| Dependencies | Website: no JavaScript libraries; build: Python + Pillow. Service tools: `npm audit` in CI, Dependabot, CodeQL weekly | Test and CodeQL workflows |
| Staging | `noindex` on every page and `Disallow: /` in robots.txt, so the copy is not listed by search engines | check_site.py; Lighthouse "blocked from indexing" |

## 3. To do (needs an owner of the GitHub organisation or your approval)
1. **Protect `main`** (create the branch at launch): ruleset requiring the Test check, no force-push or deletion
   (SECURITY.md, "Settings to switch on").
2. Turn on Dependabot alerts and security updates, secret scanning with push protection, and private vulnerability
   reporting (Settings → Code security).
3. Require two-factor sign-in for every member of the `ywamsfbayarea` organisation; at least two owners.
4. Fix SPF and add DMARC (finding 7), after you approve.
5. After launch: Cloudflare security headers, WAF rate-limit rule, bot protection, then DNSSEC (CLOUDFLARE.md).
6. Before the old hosting is cancelled: export and delete the Gravity Forms entries (finding 5), keep the full
   backup in private storage only.
7. Replace the GitHub key used by the admin service every year (calendar reminder; service/README.md).
