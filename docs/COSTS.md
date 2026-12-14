# Running costs

| Service | What it does | Plan | Monthly | Yearly |
|---|---|---|---|---|
| GitHub (organisation `ywamsfbayarea`) | Code, history, builds (Actions), hosting (Pages) | Free (public repository) | $0 | $0 |
| Cloudflare | DNS, CDN, HTTPS, firewall, DDoS, Turnstile, Web Analytics | Free | $0 | $0 |
| Cloudflare Workers + D1 | Form delivery and admin sign-in (`service/`) | Free (100,000 requests/day, 5 GB D1) | $0 | $0 |
| Resend | Sends form and admin emails | Free (3,000 emails/month, 100/day) | $0 | $0 |
| Google Workspace | Staff email | unchanged (existing) | unchanged | unchanged |
| Domain ywamsantacruz.com | Registration at Rebel.com | unchanged (existing, renews 2027-07-27) | — | current Rebel.com price |
| **New total** | | | **$0** | **$0** + the domain |

**Savings:** the WordPress hosting account at the current host (cPanel) can be cancelled about a month after launch
(after approval and a full backup, docs/BACKUP-AND-ROLLBACK.md). Whatever that plan costs today is saved each year, and
paid WordPress plugins or theme licences (Divi) no longer need renewing.

## When would anything cost money?
- **Over 100 form messages a day** (Resend free limit): Resend Pro is $20/month. Very unlikely for this site.
- **A private repository with GitHub Pages** needs GitHub Team ($4 per user per month). Not needed while the
  repository is public.
- **Cloudflare Pro** ($20–25/month) adds image optimisation and managed WAF rules. Not needed: the build already makes
  WebP images, and the site has no server software to attack.
- **Over 100,000 Worker requests a day**: Workers Paid is $5/month. The Worker only handles forms and the admin page.

Nothing paid is switched on. Any paid feature needs approval first.
