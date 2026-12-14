# Cloudflare and DNS for ywamsantacruz.com

This is the plan for putting ywamsantacruz.com behind Cloudflare (free plan) in front of GitHub Pages.
**Nothing here has been done yet.** Every step that changes nameservers, DNS records or the registrar needs approval
first (see "Approvals" at the end). Email must keep working the whole time.

## Where things are today (from `audit/dns/public-records.txt`, Dec 13 2026)

| What | Today |
|---|---|
| Registrar | **Rebel.com** (Rebel Ltd), domain expires **2027-07-27**, transfer lock on |
| DNS (nameservers) | `ns1–ns4.ispcontrol.net` (the hosting company's DNS, managed in cPanel / Rebel) |
| Website | WordPress (Divi theme, Yoast SEO) on cPanel shared hosting, LiteSpeed server, IP `107.161.37.120` |
| HTTPS | Let's Encrypt wildcard `*.ywamsantacruz.com` from the host, HTTP/2 and HTTP/3 already on |
| `www` | CNAME to the apex; the server redirects `www` → `https://ywamsantacruz.com/` (apex is the main address) |
| Email | **Google Workspace**: `MX 1 smtp.google.com` |
| DNSSEC | off (unsigned) |

### Every record found (public lookups) and what happens to it

| Name | Type | Value | At the move |
|---|---|---|---|
| `@` | A | `107.161.37.120` (old host) | **Replace** with GitHub Pages' four A records (below) |
| `www` | CNAME | `ywamsantacruz.com` | **Replace** with `ywamsfbayarea.github.io` |
| `@` | MX | `1 smtp.google.com` | **Keep exactly** (Google Workspace email) |
| `@` | TXT | `google-site-verification=fO1VVKDOhkrbD1krA9gP_32SV9mHG8DPCia5SeWWXmA` | **Keep** (Google Search Console) |
| `@` | TXT | `google-site-verification=jbKJHOKan1_4l0KcL4zZxvvJzALiTLl39t7BZr1Vut0` | **Keep** (Google Search Console / Workspace) |
| `@` | TXT | `v=spf1 ip4:107.161.37.130 include:spf.mxprotection.net +a +mx +ip4:107.161.37.14 ~all` | **Keep unchanged at the move** (see "Email security" for a recommended fix, needs approval) |
| `default._domainkey` | TXT | DKIM key of the old host's mail server | Keep while the old hosting account exists |
| `mail` | CNAME | `ywamsantacruz.com` | **Change** to an A record `107.161.37.120` (DNS only) while the old host is kept, otherwise it would follow the apex to GitHub |
| `webmail`, `cpanel`, `ftp`, `autodiscover`, `autoconfig` | A | `107.161.37.120` | Keep (DNS only, grey cloud) until the old hosting is cancelled, then delete |

Lookups only find records whose names can be guessed. **Before any change, export the full zone** from the current DNS
panel (cPanel → Zone Editor, or Rebel's DNS manager → export/screenshot every record) and save it privately (not in this
public repository). Cloudflare's own import scan (step 2 below) is a second check. Compare both with the table above.

## Target setup

```
visitor ──HTTPS──> Cloudflare (DNS, CDN, WAF, HTTP/3, Brotli) ──HTTPS──> GitHub Pages (ywamsfbayarea.github.io)
forms   ──HTTPS──> Cloudflare Worker ywamsantacruz-admin (Turnstile check, rate limit) ──> Resend ──> team inbox
email   ──────────> Google Workspace (MX unchanged)
```

DNS records in Cloudflare after the move:

| Name | Type | Value | Proxy |
|---|---|---|---|
| `@` | A | `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153` | Proxied (after the certificate step) |
| `@` | AAAA | `2606:50c0:8000::153`, `2606:50c0:8001::153`, `2606:50c0:8002::153`, `2606:50c0:8003::153` | Proxied |
| `www` | CNAME | `ywamsfbayarea.github.io` | Proxied |
| `@` | MX | `1 smtp.google.com` | (DNS only) |
| all TXT records | TXT | as today | — |
| `mail`, `webmail`, `cpanel`, `ftp`, `autodiscover`, `autoconfig` | A | `107.161.37.120` | DNS only, until the old host is cancelled |
| `_github-pages-challenge-ywamsfbayarea` | TXT | value from GitHub (org → Settings → Pages → Verified domains) | — |

(GitHub Pages addresses: https://docs.github.com/en/pages/configuring-a-custom-domain-for-your-github-pages-site/managing-a-custom-domain-for-your-github-pages-site)

## Step by step

### 1. Cloudflare account (free)
1. Sign up with a **shared organisational address** (not a personal one), turn on two-factor sign-in, and add a second
   administrator under Manage account → Members so the site never depends on one person.
2. If the Bay Area's Cloudflare account belongs to the same team, adding the zone there is fine; keep separate API tokens
   per site.

### 2. Add the site, check the imported records (no live change yet)
1. Add a site → `ywamsantacruz.com` → **Free** plan. Cloudflare scans the current DNS.
2. Compare the scanned records with the full zone export and the table above. Add anything missing.
   **Check the MX and every TXT record character by character.**
3. Set every record to **DNS only (grey cloud)** for now, including `@` and `www`, which still point at the old host.
   At this point Cloudflare holds a copy; the internet still uses the old nameservers.

### 3. Switch nameservers at Rebel.com (needs approval: this is the live change)
1. Rebel.com → the domain → Nameservers → replace `ns1–ns4.ispcontrol.net` with the two Cloudflare nameservers shown.
2. Wait for Cloudflare to say the site is Active (minutes to a few hours). The website and email keep working
   throughout, because the records are identical and still point at the old host and Google.
3. Test: send an email to and from a Workspace address; open the old website.

### 4. Point the website at GitHub Pages (needs approval)
Done only after the staging site has been approved (docs/LAUNCH.md).
1. GitHub → repository → Settings → Pages → **Custom domain** `ywamsantacruz.com` → Save (the build writes `CNAME`).
2. Cloudflare DNS: change `@` to the four GitHub A records (+ AAAA), `www` to the CNAME `ywamsfbayarea.github.io`,
   `mail` to an A record `107.161.37.120`. **Keep them grey (DNS only)** for now.
3. GitHub Pages issues its own certificate. When Settings → Pages shows the DNS check passed, tick **Enforce HTTPS**
   (can take up to an hour).
4. Then turn `@` and `www` to **Proxied** (orange cloud).

### 5. SSL/TLS (Cloudflare → SSL/TLS)
- Encryption mode: **Full (strict)**, only after step 4.3 (GitHub's certificate is valid for ywamsantacruz.com).
  Check with `curl -svo /dev/null https://ywamsantacruz.com --resolve ywamsantacruz.com:443:185.199.108.153`.
- Edge Certificates: **Always Use HTTPS** on, **Automatic HTTPS Rewrites** on, minimum TLS **1.2**, TLS 1.3 on.
- **HSTS**: turn on only after a week without problems: max-age 6 months first, include subdomains **off** (the cPanel
  subdomains may still be http), preload off. Later 12 months.
- Certificate renewal: GitHub renews its certificate through the proxy (HTTP-01). If Pages ever shows a certificate
  error, set `@`/`www` to grey for an hour, let it renew, then orange again.

### 6. Speed (all free)
- Speed → Optimization: **Brotli** is on by default for all plans; **HTTP/2**, **HTTP/3 (QUIC)** and **0-RTT** on
  (Network tab). Early Hints on. Leave Rocket Loader **off** (it breaks the strict Content-Security-Policy and the forms).
- Caching → Configuration: Browser Cache TTL **Respect existing headers**.
- Cache Rules (free plan has a small number; 3 are used):
  1. `URI Path starts with /assets/ or /uploads/` → Eligible for cache, Edge TTL **1 month**, Browser TTL **1 week**
     (file names of CSS/JS carry `?v=<hash>`; photos never change name).
  2. `URI Path starts with /admin/` → **Bypass cache**.
  3. Everything else (HTML) → Eligible for cache, Edge TTL **2 hours**, Browser TTL respect origin (GitHub sends 10 min).
     Purged on every deploy (below).
- **Purge after deploy**: create an API token with only *Zone → Cache Purge* for this zone, save it as repository
  secret `CLOUDFLARE_PURGE_TOKEN` and the zone ID as variable `CLOUDFLARE_ZONE_ID`. The Build site workflow then purges
  the cache after each deploy (step "Purge Cloudflare cache"; skipped while they are not set).

### 7. Security headers (Rules → Transform Rules → Modify Response Header, "All incoming requests")
GitHub Pages can't send custom headers, so Cloudflare adds them. One rule, *set static*:

| Header | Value |
|---|---|
| `X-Content-Type-Options` | `nosniff` |
| `X-Frame-Options` | `SAMEORIGIN` |
| `Referrer-Policy` | `strict-origin-when-cross-origin` |
| `Permissions-Policy` | `camera=(), microphone=(), geolocation=(), payment=(), usb=(), interest-cohort=()` |
| `Cross-Origin-Opener-Policy` | `same-origin-allow-popups` |
| `Content-Security-Policy` | `frame-ancestors 'self'; upgrade-insecure-requests` |

The full Content-Security-Policy is in each page's `<meta http-equiv>` (made by `csp()` in build.py, strict: no inline
scripts except on the Donate page's Click & Pledge widget). Keep it there so it travels with the site to any host.

### 8. Protection (all free)
- Security → **DDoS**: always on (automatic, all plans).
- Security → Bots: **Bot Fight Mode** on. If it ever blocks the GitHub Actions link checker or an uptime monitor,
  turn it off; it can't make exceptions on the free plan.
- Security → Settings: Security level **Medium**; Browser Integrity Check on; Challenge Passage 30 min.
- WAF → Custom rules (free plan allows a few):
  1. Block `(http.request.uri.path contains "/wp-login.php") or (http.request.uri.path contains "/xmlrpc.php") or
     (http.request.uri.path contains "/wp-admin")` → **Block**. The new site has no WordPress, so these are only attacks.
  2. Managed Challenge for `(http.request.uri.path eq "/admin/") and (ip.geoip.country ne "US")`. Optional: only if
     no editor signs in from abroad (YWAM staff travel; leave off if unsure).
- WAF → Rate limiting rules (free plan: 1 rule, 10-second window): `URI Path starts with /admin/` → 30 requests per
  10 s per IP → Block for 10 s. The forms are limited by the Worker itself (5 per visitor per 10 minutes) and by
  Turnstile.
- **Turnstile** (free): Turnstile → Add widget → domains `ywamsantacruz.com`, `ywamsfbayarea.github.io` → mode
  *Managed*. Put the **site key** in Admin → Settings → Turnstile site key (`turnstile_site_key` in settings.json, it is
  public) and the **secret key** as Worker secret `TURNSTILE_SECRET` (repository secret of the same name, copied by the
  Deploy admin service workflow). Turn both on together; either alone makes forms fail or the check pointless.

### 9. DNSSEC (after a week of stable operation)
1. Cloudflare → DNS → Settings → **Enable DNSSEC**. It shows a DS record.
2. Check that Rebel.com accepts DS records for .com (its domain manager has a DNSSEC / DS section for most TLDs; if it
   doesn't, ask Rebel support, or leave DNSSEC off, which is today's state).
3. Add the DS record at Rebel. Verify with https://dnsviz.net/d/ywamsantacruz.com/dnssec/.
**Before ever moving nameservers again, turn DNSSEC off first** (remove DS at Rebel, wait 48 h), or the domain goes dark.

### 10. Redirects of old WordPress addresses
- The build makes a small page at every old address that moved (`content/redirects.json`), which sends visitors and
  search engines on (meta refresh + canonical). That works on any host.
- For true **301** redirects (best for Google), Cloudflare **Bulk Redirects** can import `docs/redirects.csv`
  (generated by `tools/redirects_csv.py`). Free-plan limits for Bulk Redirects have changed over time; check
  Rules → Bulk Redirects in the dashboard before relying on it. Old WordPress-only addresses (`/feed/`,
  `/wp-content/uploads/...`, `/?p=123`) are covered there too.

## Email security (recommended, needs approval, independent of the website move)
The current records have three problems that can send your Workspace email to spam:
1. **SPF doesn't list Google.** Google Workspace sends from `_spf.google.com`, which isn't in the record.
   Recommended: `v=spf1 include:_spf.google.com include:spf.mxprotection.net ip4:107.161.37.130 ip4:107.161.37.14 ~all`
   now (keeps the old host's senders), and after the old hosting is cancelled: `v=spf1 include:_spf.google.com ~all`.
   (The form service sends from `send.ywamsantacruz.com` through Resend, which has its own SPF on that subdomain.)
2. **No Google DKIM.** Google Admin → Apps → Google Workspace → Gmail → Authenticate email → Generate new record →
   add the `google._domainkey` TXT it shows → Start authentication.
3. **No DMARC.** Add `_dmarc` TXT `v=DMARC1; p=none; rua=mailto:<a monitored address>` first; after a month of clean
   reports, move to `p=quarantine`.

## Free vs. paid
Everything above works on the **free** plan. Paid-only features we are *not* using: Argo Smart Routing, Cache Reserve,
Image Polish/Resizing (the build already makes WebP and resized photos), custom WAF managed rulesets (Pro, $20+/month),
advanced rate limiting, Page Shield. None is needed for a site of this size.

## Approvals needed before each live change
- [ ] Step 3: change nameservers at Rebel.com from ispcontrol.net to Cloudflare
- [ ] Step 4: point `@`/`www` at GitHub Pages (website switch)
- [ ] Step 9: DNSSEC
- [ ] Email security: SPF / DKIM / DMARC changes
- [ ] Old hosting: cancel only after a month of stable operation (docs/BACKUP-AND-ROLLBACK.md)
