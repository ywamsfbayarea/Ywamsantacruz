# Import report

Made by `tools/import_wordpress.py` from the crawl in `audit/`. Run it again only to redo the import: it overwrites `content/pages/`.

## Pages

| Old address | New address | Type | Sections | Forms |
|---|---|---|---|---|
| `/` | `/` | index | 10 | 1 |
| `/alabasterworship/` | `/alabasterworship/` | page | 3 | 0 |
| `/apostello-application/` | `/apostello-application/` | page | 1 | 1 |
| `/apostello/` | `/apostello/` | index | 8 | 1 |
| `/apply/` | `/apply/` | index | 2 | 1 |
| `/beliefs-and-values/` | `/beliefs-and-values/` | index | 5 | 0 |
| `/bible-school-staff-gathering/` | `/bible-school-staff-gathering/` | index | 2 | 1 |
| `/biblecorecourse/` | `/biblecorecourse/` | page | 2 | 0 |
| `/1131-2/` | `/blog/` | list | 1 | 0 |
| `/bring-a-team/` | `/bring-a-team/` | page | 2 | 0 |
| `/donate/` | `/donate/` | index | 2 | 0 |
| `/dts/` | `/dts/` | page | 11 | 0 |
| `/endbiblepovertynow/` | `/endbiblepovertynow/` | index | 2 | 0 |
| `/gallery/` | `/gallery/` | index | 3 | 0 |
| `/ignite/` | `/ignite/` | page | 2 | 0 |
| `/ignite1__trashed/application/` | `/ignite/application/` | page | 2 | 1 |
| `/is-dts-worth-it/` | `/is-dts-worth-it/` | post | 1 | 0 |
| `/join-us/` | `/join-us/` | index | 2 | 0 |
| `/legacy/` | `/legacy/` | index | 5 | 1 |
| `/legacyapplication/` | `/legacyapplication/` | page | 2 | 1 |
| `/music/` | `/music/` | index | 3 | 0 |
| `/outreach-inquiry/` | `/outreach-inquiry/` | index | 2 | 1 |
| `/physicalfitness/` | `/physicalfitness/` | index | 3 | 0 |
| `/references/` | `/references/` | index | 2 | 1 |
| `/staff-opportunities/` | `/staff-opportunities/` | index | 2 | 1 |
| `/sustainable-living/` | `/sustainable-living/` | index | 3 | 0 |
| `/training/` | `/training/` | index | 2 | 0 |
| `/why-i-chose-to-do-a-discipleship-training-school/` | `/why-i-chose-to-do-a-discipleship-training-school/` | post | 1 | 0 |
| `/ywam-santa-cruz/` | `/ywam-santa-cruz/` | page | 6 | 1 |

## Addresses that change

| Old | New | Why |
|---|---|---|
| `/1131-2/` | `/blog/` | clearer blog address |
| `/1131-2/page/2/` | `/blog/` | all posts fit on one page |
| `/ignite1__trashed/application/` | `/ignite/application/` | the old address has "trashed" in it; /ignite/application/ already redirected there |
| `/sustainable%20living/` | `/sustainable-living/` | duplicate of /sustainable-living/ |
| `/sustainable living/` | `/sustainable-living/` | duplicate of /sustainable-living/ |
| `/author/lindsay/` | `/blog/` | author archive |
| `/author/shane/` | `/blog/` | author archive |
| `/category/uncategorized/` | `/blog/` | category archive |
| `/hello-world/` | `/blog/` | WordPress's sample post, not ministry content |
| `/worshiptrack/` | `/music/` | returned 404 on the old site; the MUSIC heading on /dts/ linked to it |

## Left out or changed

| Page | What | Why |
|---|---|---|
| `/join-us/` | button "PBJ&J" | it linked nowhere (#) |
| `/ywam-santa-cruz/` | slider button "CONNECT" | it linked nowhere (#) |
| `/ywam-santa-cruz/` | slider button "LEARN MORE" | it linked nowhere (#) |

## Files

66 files copied to `content/uploads/`.

Could not get:

- https://ywamsantacruz.com/wp-content/uploads/2021/10/Santa-Cruz_12.jpeg
- https://ywamsantacruz.com/wp-content/uploads/2021/10/Santa-Cruz_13.jpeg
