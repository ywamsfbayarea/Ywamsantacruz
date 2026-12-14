# Launch plan: from staging to ywamsantacruz.com

**Status (Dec 14 2026):** the new site is complete on staging, https://ywamsfbayarea.github.io/Ywamsantacruz/ (hidden
from search engines). **Nothing live has changed**: ywamsantacruz.com is still the WordPress site, DNS is still at
ispcontrol.net, email is untouched. Every step marked **APPROVAL** waits for a yes from YWAM Santa Cruz leadership.
**Never paste a key, token or password into a chat or an email**: each goes only into the box named in the step.

The order is chosen so that each step can be undone on its own, and email keeps working throughout.

## Phase A: review (no live change)

1. **Review staging** on a phone and a computer: every page, the menu, Apply Now and Give. Compare with the old site
   (`audit/screenshots/` or ywamsantacruz.com). Send corrections (by email or as GitHub issues).
2. **Answer docs/CONTENT-QUESTIONS.md**: current dates and prices, form recipients, alt text for 14 photos. Editors can
   make the changes in the admin page once it is connected (phase B), or the developer does it.
3. **APPROVAL: repository.** It lives at `github.com/ywamsfbayarea/Ywamsantacruz`, **public** (required for free GitHub
   Pages). It holds only public content and the public snapshot of the old site in `audit/`. Confirm the owner
   (organisation `ywamsfbayarea`) and visibility, or say where it should live instead.
4. **Create `main`.** Merge the working branch `claude/ywam-santa-cruz-migration-iydlqx` into a new `main` (a pull request
   on GitHub), make `main` the default branch (Settings → General), then:
   - in `.github/workflows/build.yml` remove `'claude/**'` from the push branches, so only `main` publishes;
   - add the `main` ruleset and code-security settings listed in SECURITY.md.

## Phase B: form and admin service (no change to the live site)

5. **APPROVAL: accounts.** Create (free) a Cloudflare account and a Resend account with a shared organisational address,
   two-factor sign-in on, and a second administrator each. Nothing paid is needed (docs/COSTS.md).
6. Follow `service/README.md` steps 1–3: deploy the service, add its secrets (SETUP_KEY, GITHUB_TOKEN, RESEND_KEY,
   TURNSTILE_SECRET). Its address looks like `https://ywamsantacruz-admin.<name>.workers.dev`.
7. **APPROVAL: DNS record for email sending.** Resend needs 3–4 new DNS records (`send.` and `resend._domainkey`). They
   don't touch MX, SPF or Google records. Add them at the current DNS (cPanel → Zone Editor) or wait until phase D.
   Until then the forms show "please email us instead" and the admin shows invitation links to copy.
8. **Turnstile** (Cloudflare → Turnstile → Add site, hostnames `ywamsantacruz.com` and `ywamsfbayarea.github.io`):
   put the site key in Admin → Settings (`turnstile_site_key`) and the secret in the service (`TURNSTILE_SECRET`).
9. Connect the site: in `admin/index.html` set the `admin-service` meta to the service address and add it to that file's
   `connect-src` (the comment explains). While testing on staging, add `https://ywamsfbayarea.github.io` to
   `ALLOWED_ORIGINS` in `service/wrangler.toml`.
10. Admin → **Settings → Form emails**: the address(es) from CONTENT-QUESTIONS #13.
11. **First sign-in**: open `/admin/` on staging, enter the SETUP_KEY, create the first administrator. Invitation and
    password-reset emails link to `ADMIN_URL` (ywamsantacruz.com/admin/), which is still WordPress until go-live: either
    invite editors after phase E, or set `ADMIN_URL` to the staging admin address for now and back at step 19.

## Phase C: test and approve the forms (no change to the live site)

12. On staging, send **each of the 11 forms** with fake data (docs/TESTING.md, "How to test forms on staging"). Check
    each arrives complete, at the right address, and that replying goes to the sender.
13. **APPROVAL: application forms.** The office confirms the new forms work and that receiving applications by email
    is acceptable for the sensitive answers (CONTENT-QUESTIONS #14). Until this approval, the old Gravity Forms stay
    the way people apply, so the website does not move.
14. **APPROVAL: dates and prices.** Once confirmed, un-hide the schools in Admin → Schools & dates if you want the
    program cards.

## Phase D: backups, then Cloudflare DNS (live, but nothing visible changes)

15. **Backups (before any DNS change):**
    - Full cPanel backup and database backup of the WordPress site (docs/BACKUP-AND-ROLLBACK.md), stored privately.
    - Export the Gravity Forms entries if the office still needs them (private storage only).
    - **Export the DNS zone** from cPanel → Zone Editor (every record), stored privately. Compare with the table in
      docs/CLOUDFLARE.md.
16. Cloudflare: add `ywamsantacruz.com` (Free plan), check every imported record against the export, **all grey
    (DNS only)** (CLOUDFLARE.md step 2).
17. **APPROVAL: nameservers.** At Rebel.com, change the nameservers to Cloudflare's two (CLOUDFLARE.md step 3). The
    records are identical, so the old site and email keep working. Test email both ways. Wait a day.

## Phase E: go live (APPROVAL: production DNS change)

Pick a quiet weekday morning, with someone who can check email and forms on hand.

18. GitHub → Settings → Pages → **Custom domain** `ywamsantacruz.com` → Save.
19. Repository variables (Settings → Secrets and variables → Actions → Variables): `SITE_BASE` = `/`, `INDEXING` = `1`.
    In `service/wrangler.toml`: `ALLOWED_ORIGINS` back to the two ywamsantacruz.com addresses (remove the github.io
    one) and `ADMIN_URL` / `SITE_URL` to `https://ywamsantacruz.com/admin/` and `https://ywamsantacruz.com/`. Push;
    both workflows run. Accounts carry over.
20. Cloudflare DNS: `@` → GitHub's A and AAAA records, `www` → CNAME `ywamsfbayarea.github.io`, `mail` → A
    `107.161.37.120`, all grey at first (CLOUDFLARE.md step 4). **MX, SPF, DKIM, Google verification records: no change.**
21. When Pages shows the DNS check passed: **Enforce HTTPS**. Then `@` and `www` orange (proxied), SSL **Full (strict)**,
    speed, headers, protection and redirect settings (CLOUDFLARE.md steps 5–8 and 10).
22. **Launch-day checks** (docs/BACKUP-AND-ROLLBACK.md): both addresses open with a padlock; email in and out works;
    each form once; every Give button opens the right Click & Pledge page (no payment); every Apply button; a few old
    addresses from docs/URL-MAP.md; `robots.txt` now allows search engines.
23. Google Search Console (verification records are kept): submit `https://ywamsantacruz.com/sitemap.xml`; use URL
    Inspection on the home page.

**If anything goes wrong**: docs/BACKUP-AND-ROLLBACK.md, "Rollback plan". Going back to WordPress is a DNS change
(about 5 minutes), because the old hosting stays untouched.

## Phase F: after launch

24. Day 1–7: watch the form inbox, Cloudflare Analytics and Search Console "Pages" for errors. Measure with
    PageSpeed Insights and add the numbers to docs/PERFORMANCE.md.
25. After a week: HSTS (6 months), then DNSSEC (CLOUDFLARE.md step 9; add the DS record at Rebel.com).
26. **APPROVAL: email security.** Fix SPF (add Google) and add DMARC in monitoring mode (CLOUDFLARE.md, "Email
    security"). Independent of the website.
27. After a month without problems: **APPROVAL** to cancel the old WordPress hosting plan, only after the backup has
    been opened and checked and the Gravity Forms entries are dealt with. Cancel the hosting only, never the domain.
28. Calendar reminders: GitHub key for the service (yearly), domain renewal (expires 2027-07-27 at Rebel.com).

## Approvals checklist

| # | Decision | Who | Done |
|---|---|---|---|
| 3 | Repository owner and public visibility | leadership | ☐ |
| 5 | Cloudflare and Resend accounts (free) | leadership | ☐ |
| 7 | Resend DNS records | leadership | ☐ |
| 13 | New application forms replace Gravity Forms; applications by email | office + leadership | ☐ |
| 14 | Dates and prices confirmed | office | ☐ |
| 17 | Nameservers to Cloudflare | leadership | ☐ |
| E | Website DNS to GitHub Pages (go live) | leadership | ☐ |
| 26 | SPF / DMARC change | leadership + whoever manages Google Workspace | ☐ |
| 27 | Cancel the old hosting | leadership | ☐ |
