# Security

## Reporting a problem
If you find a security problem in this website, please email the YWAM Santa Cruz office (the address in the
"Have questions? Contact us" band and the footer of every page) or open a private report under this repository's **Security → Report a
vulnerability**. Please don't open a public issue for it.

## How the site is protected

**No server to break into.** The public website is plain HTML files on GitHub Pages. There is no WordPress, PHP or
database behind it, so the usual WordPress attacks (plugins, `wp-login.php`, `xmlrpc.php`) have nothing to hit.

**Content-Security-Policy.** Every page carries a strict policy (`csp()` in `build.py`): scripts only from this site,
Cloudflare Web Analytics / Google Analytics (only if turned on) and, on pages with forms, Cloudflare Turnstile.
Inline scripts are allowed only on a page that contains an administrator-approved code block (the Click & Pledge giving
widget). `object-src 'none'`, `base-uri 'self'`, `form-action` limited to this site and Click & Pledge,
`upgrade-insecure-requests`. Further headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`,
`Permissions-Policy`, HSTS) are added by Cloudflare (docs/CLOUDFLARE.md step 7).

**Everything editors type is cleaned.** Rich text is rebuilt from a real HTML parse with an allow-list of tags (`rich()`
in build.py); links may only be site paths, https, mailto or tel. Only administrators can add or change embedded code.

**Forms** (contact, applications, references, staff, outreach and event sign-ups) go to a Cloudflare Worker (`service/`):
- Checks: allowed origin only (CORS), Cloudflare Turnstile (when the secret is set), a hidden honeypot field, at most
  100 fields of 5,000 characters, **5 messages per visitor per 10 minutes**, server-side validation of every field.
- **Nothing a visitor sends is stored.** The message is emailed to the team (Resend) and forgotten. For the rate limit
  only a salted hash of the visitor's IP address and a time are kept, for one hour.
- Applicant details therefore live only in the team's mailbox, never in this repository or on the website. The
  application forms ask for sensitive answers (health, background, details of minors), so: the email goes only to the
  address set in Admin → Settings (`form_email`), mail travels over TLS, and the staff who read it should keep it in
  the Google Workspace account and delete it when the application is decided. The new site only goes live after the office has
  sent test applications through every form and approved them (docs/LAUNCH.md); until then the old WordPress site and
  its Gravity Forms stay in use at ywamsantacruz.com.
- Donations: the site never sees card details. Give buttons go to Click & Pledge's own secure pages.

**Admin page** (`/admin/`): email + password accounts (PBKDF2-SHA256, 100,000 rounds), sessions expire after 45 minutes
idle / 12 hours, accounts lock for 15 minutes after 8 wrong passwords, three levels (administrator, editor,
contributor) with approval for contributors, and an audit log. The only GitHub key lives as an encrypted Cloudflare
Worker secret, never in a browser. The admin page itself has its own strict CSP and `noindex`.

**Secrets** are never in this repository: GitHub Actions secrets and Cloudflare Worker secrets only. The Test workflow
fails if anything that looks like a key or token is committed. `.env`, `.dev.vars`, `*.key`, `*.pem` are git-ignored.

**Dependencies** are few: the website has none (no JavaScript libraries; Python + Pillow only at build time). The
service's tooling (wrangler/Miniflare) is checked by `npm audit` in CI and kept current by Dependabot. CodeQL scans
the JavaScript and Python weekly and on every pull request.

**Public repository rules.** Nothing private goes in: no applicant or donor data, no form submissions, no personal
phone numbers or home addresses unless already public on the site, no full WordPress/cPanel backups (those contain
user accounts and form entries; keep them in private storage, see docs/BACKUP-AND-ROLLBACK.md).

## Settings to switch on in GitHub (an organisation owner)
- Settings → **Rules → Rulesets → New branch ruleset** for `main`: require a pull request (or allow only the admin
  service and administrators to push), require the **Test** status check, block force pushes and deletion.
- Settings → **Code security**: Dependabot alerts **on**, Dependabot security updates **on**, Secret scanning **on**,
  Push protection **on**, Private vulnerability reporting **on**.
- Organisation → **Members**: at least two owners, everyone with two-factor authentication required
  (Organisation settings → Authentication security → Require two-factor authentication).
- Give people the least access they need: editors use the website admin page, not GitHub. Only the people who maintain
  the code need GitHub access (Write), and only owners administer.
