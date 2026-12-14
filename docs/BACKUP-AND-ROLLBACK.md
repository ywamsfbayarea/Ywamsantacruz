# Backups, restoring and rollback

## What is backed up, and where

| What | Where it lives | How it is kept safe |
|---|---|---|
| Every page, photo, setting, school date | this GitHub repository (`content/`) | Every change is a commit; nothing is ever lost. Clone it anywhere: `git clone https://github.com/ywamsfbayarea/Ywamsantacruz` |
| Website code | this repository | Same |
| Snapshot of the old WordPress site (public pages, linked photos and documents, inventory, screenshots) | `audit/` in this repository | Made by Actions → **Audit old site** (run it again any time before the old host is cancelled) |
| **Complete** old site: WordPress database, every upload, theme, email settings | the old host (cPanel) | **Download a full cPanel backup before the DNS switch** (below) and keep it in private storage. It contains private data (user accounts, form entries, comments): **never put it in this public repository** |
| Admin accounts and pending changes | Cloudflare D1 database `ywamsantacruz-admin` | D1 *Time Travel* restores any minute of the last 30 days (free). Losing it only means re-inviting editors; no website content is stored there |
| Contact-form messages | team mailboxes (Google Workspace) | Not stored by the website at all |
| DNS records | Cloudflare (after the move) / ispcontrol.net (today) | Export before every change (DNS → Records → Export, or Zone Editor). Keep the file privately |

### Full backup of the old WordPress site (once, before launch; again before cancelling)
1. Sign in to the old host's cPanel (Rebel.com hosting).
2. **Backup** (or *Backup Wizard*) → **Download a Full Account Backup** → wait for the email → download the
   `.tar.gz`. Also download **MySQL database** backups on the same page.
3. Optional: in WordPress → Tools → **Export** → All content (an XML file with every post and page).
4. Store these in the organisation's Google Drive (a folder only leadership can open). Never email them; never commit them.

## Restoring an earlier version of the website
- **One page**: Admin → Pages → the page → **History** → pick a version → Restore. It goes live in about 2 minutes.
- **Everything at a point in time** (a developer): `git log` to find the last good commit, then
  `git revert <bad commits>` and push to `main`; the Build site workflow publishes it.
- **Redeploy what is there now**: Actions → Build site → **Run workflow**.
- **A broken build**: the old version stays live (GitHub Pages only switches after a successful build). Read the
  failing step's log, fix, push.

## Rollback plan for the launch (switch back to the old WordPress site)
The old hosting stays paid and untouched until the new site has run well for at least a month, so going back is a DNS
change, not a rebuild.

| Situation | Do this | Time to effect |
|---|---|---|
| Problems right after pointing DNS at GitHub (step 4 of docs/CLOUDFLARE.md) | Cloudflare DNS: set `@` back to A `107.161.37.120` and `www` back to CNAME `ywamsantacruz.com` (grey cloud), remove the custom domain in GitHub Pages | ~5 minutes (Cloudflare TTL) |
| Problems after the nameserver move (email or anything odd) | Rebel.com → nameservers back to `ns1.ispcontrol.net` … `ns4.ispcontrol.net` (the old zone is still there, unchanged) | 1–24 hours |
| DNSSEC was turned on and the domain stops resolving | Remove the DS record at Rebel.com (then fix calmly; never move nameservers while DS is set) | 1–24 hours |
| A bad content edit | Admin → History → Restore | ~2 minutes |

Before launch, write down (privately): the Rebel.com login owner, the cPanel login, and the Cloudflare login, each
with two-factor sign-in and at least two people who can get in.

### Launch-day checks (in this order)
1. `https://ywamsantacruz.com` and `https://www.ywamsantacruz.com` open the new site with a padlock.
2. Send a test email to and from a `@ywamsantacruz.com` Workspace address (MX unchanged).
3. Send each contact form once with test data ("TEST — please ignore"), check it arrives.
4. Press every Donate / Give button: each opens the right Click & Pledge page (don't complete a payment).
5. Every Apply button opens the right application.
6. Old addresses from `docs/URL-MAP.md` still lead to the right pages.
7. Google Search Console: both verification records still present; submit `https://ywamsantacruz.com/sitemap.xml`.

## When to cancel the old hosting
Only after (a) a month without problems, (b) the full cPanel backup is downloaded and opened once to check it, (c)
`mail`, `webmail`, `cpanel`, `ftp`, `autodiscover`, `autoconfig` and the old SPF/DKIM entries are no longer needed.
**Check first whether the domain registration is bundled with the hosting at Rebel.com**: cancel the hosting plan only,
never the domain. Needs explicit approval.
