# Old address → new address

Every address found on the old WordPress site (crawl and sitemap, `audit/inventory.json`) and where it leads now.
Made by `tools/url_map.py` (run after `python3 build.py`; the Test workflow runs it, so a missing page fails the build).
Moved addresses are listed in `content/redirects.json` (a developer edits it; see docs/MAINTENANCE.md). On GitHub Pages each one is
a small page that forwards instantly and tells Google the new address (canonical link); after the move to Cloudflare
they also become real 301 redirects (docs/CLOUDFLARE.md step 10, `docs/redirects.csv` for Bulk Redirects).

| Old address | New address | What happens | Check |
|---|---|---|---|
| `/` | `/` | same address | ok |
| `/1131-2/` | `/blog/` | moved (permanent redirect) | ok |
| `/1131-2/page/2/` | `/blog/` | moved (permanent redirect) | ok |
| `/alabasterworship/` | `/alabasterworship/` | same address | ok |
| `/apostello-application/` | `/apostello-application/` | same address | ok |
| `/apostello/` | `/apostello/` | same address | ok |
| `/apply/` | `/apply/` | same address | ok |
| `/author/lindsay/` | `/blog/` | moved (permanent redirect) | ok |
| `/author/shane/` | `/blog/` | moved (permanent redirect) | ok |
| `/beliefs-and-values/` | `/beliefs-and-values/` | same address | ok |
| `/bible-school-staff-gathering/` | `/bible-school-staff-gathering/` | same address | ok |
| `/biblecorecourse/` | `/biblecorecourse/` | same address | ok |
| `/bring-a-team/` | `/bring-a-team/` | same address | ok |
| `/category/uncategorized/` | `/blog/` | moved (permanent redirect) | ok |
| `/donate/` | `/donate/` | same address | ok |
| `/dts/` | `/dts/` | same address | ok |
| `/endbiblepovertynow/` | `/endbiblepovertynow/` | same address | ok |
| `/gallery/` | `/gallery/` | same address | ok |
| `/hello-world/` | `/blog/` | moved (permanent redirect) | ok |
| `/ignite/` | `/ignite/` | same address | ok |
| `/ignite/application/` | `/ignite/application/` | same address | ok |
| `/ignite1__trashed/application/` | `/ignite/application/` | moved (permanent redirect) | ok |
| `/imunify-bot-check` | — | not a page: the old host's bot check | ok |
| `/is-dts-worth-it/` | `/is-dts-worth-it/` | same address | ok |
| `/join-us/` | `/join-us/` | same address | ok |
| `/legacy/` | `/legacy/` | same address | ok |
| `/legacyapplication/` | `/legacyapplication/` | same address | ok |
| `/music/` | `/music/` | same address | ok |
| `/outreach-inquiry/` | `/outreach-inquiry/` | same address | ok |
| `/physicalfitness/` | `/physicalfitness/` | same address | ok |
| `/references/` | `/references/` | same address | ok |
| `/staff-opportunities/` | `/staff-opportunities/` | same address | ok |
| `/sustainable%20living/` | `/sustainable-living/` | moved (permanent redirect) | ok |
| `/sustainable-living/` | `/sustainable-living/` | same address | ok |
| `/training/` | `/training/` | same address | ok |
| `/why-i-chose-to-do-a-discipleship-training-school/` | `/why-i-chose-to-do-a-discipleship-training-school/` | same address | ok |
| `/worshiptrack/` | `/music/` | moved (permanent redirect) | ok |
| `/ywam-santa-cruz/` | `/ywam-santa-cruz/` | same address | ok |

## Other old addresses that are redirected

Not pages in the crawl, but linked from somewhere (files, feeds, a mistyped address).

| Old address | New address | Check |
|---|---|---|
| `/feed/` | `/feed.xml` | ok |
| `/comments/feed/` | `/feed.xml` | ok |
| `/wp-content/uploads/2021/09/Liability-Form-YWAM-SC.pdf` | `/uploads/Liability-Form-YWAM-SC.pdf` | ok |
| `/wp-content/uploads/2021/09/Moral-Standard-Agreement-YWAM-SC.pdf` | `/uploads/Moral-Standard-Agreement-YWAM-SC.pdf` | ok |
| `/wp-content/uploads/2021/09/Statement-of-Burial-YWAM-SC.pdf` | `/uploads/Statement-of-Burial-YWAM-SC.pdf` | ok |

## WordPress system addresses

`/wp-admin/`, `/wp-login.php`, `/xmlrpc.php`, `/wp-json/…` and `/?p=123` style links no longer exist: they show the
friendly 404 page (which links to the main pages). There is nothing to log in to, so
nothing to attack. Old photo addresses under `/wp-content/uploads/…` are not redirected one by one: search engines
re-find the photos on the new pages, and the three PDFs that were linked from forms are redirected above.

43 old addresses checked, 0 problems.
