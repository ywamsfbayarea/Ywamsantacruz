# Page migration report

From WordPress (Divi 4.27.5 theme, Gravity Forms, Yoast SEO) at ywamsantacruz.com to the static site in this
repository. Crawled on December 13–14, 2026: 38 addresses (the whole sitemap plus every internal link), 0 left out.
The import is done by `tools/import_wordpress.py` from the saved copy in `audit/source/`; its raw log is
`audit/import-report.md`. Screenshots of every old page (phone and desktop) are in `audit/screenshots/`.

**Rule followed throughout:** words, dates, prices, names and giving links were copied exactly. Nothing was rewritten,
corrected or brought up to date. Things that look out of date are listed for the office in docs/CONTENT-QUESTIONS.md.

## Summary

| | Old site | New site |
|---|---|---|
| Pages and posts | 26 pages, a blog list, 2 blog posts, plus WordPress's sample post, archives and a duplicate address | 26 pages, the blog list and 2 blog posts (every real page kept) |
| Forms | 11 Gravity Forms + a Divi contact form on most pages | the same 11 forms + a "Have questions?" contact band on the same pages |
| Photos and documents | 66 files used by the pages | 66 files, originals kept, plus phone-sized WebP copies made at build time |
| Text kept (words on the old page found on the new one) | | 90–100 % on content pages; lower figures are explained below (a 250-country list, the blog list printing whole posts, very short pages) |
| Addresses | | 38 of 38 old addresses work: 29 unchanged, 9 forward to the new address (docs/URL-MAP.md) |

## Page by page

Status **Copied** means every text block, heading, photo, button and link of the old page is on the new page in the
same order. "Text kept" is the share of the old page's words that are on the new page (measured by script; the
missing words are explained in the notes).

| Page | Old address → new | Contents | Text kept | Status and notes |
|---|---|---|---|---|
| Home (DTS) | `/` | 10 sections, 10 photos, gallery, contact form | 97 % | Copied. Only the footer credit and repeated site name differ. |
| DTS | `/dts/` | 11 sections, 6 photos, gallery, countdown | 94 % | Copied. The countdown (to Sept 14 2026) has passed, so it hides itself (CONTENT-QUESTIONS #9). Track tiles (Sustainable Living, Physical Fitness, Music) are photo cards. |
| Biblical Core Course | `/biblecorecourse/` | dates, price | 97 % | Copied. |
| APOSTELLO | `/apostello/` | 8 sections, 3 photos, contact form | 94 % | Copied. |
| APOSTELLO application | `/apostello-application/` | form (16 questions) | 96 % | Copied. Date fields use the phone's date picker instead of "mm/dd/yyyy" boxes. |
| Legacy | `/legacy/` | 5 sections, prices, form | 100 % | Copied. |
| Legacy application | `/legacyapplication/` | form (14 questions) | 95 % | Copied (date picker as above). |
| IGNITE | `/ignite/` | dates, price | 97 % | Copied. |
| IGNITE application | `/ignite1__trashed/application/` → `/ignite/application/` | form (15 questions) | 94 % | Copied (date picker). The old address had "trashed" in it; it forwards. |
| Training | `/training/` | 4 photo cards | 69 %* | Copied. *A very short page: only the site name in the footer differs. |
| Sustainable Living | `/sustainable-living/` (also `/sustainable%20living/`) | text, photo | 98 % | Copied; the duplicate address forwards. |
| Physical Fitness | `/physicalfitness/` | text, photo | 98 % | Copied. |
| Music | `/music/` (also `/worshiptrack/`) | text, photo | 98 % | Copied. `/worshiptrack/` was a broken link on the old /dts/ page; it now forwards to Music. |
| Alabaster Worship | `/alabasterworship/` | text | 81 %* | Copied. *Short page; footer differences only. |
| Join Us | `/join-us/` | 6 photo cards | 74 %* | Copied, except the "PBJ&J" button, which linked nowhere (CONTENT-QUESTIONS #19). |
| Staff Opportunities | `/staff-opportunities/` | 5-step form (43 questions) | 27 %** | Copied. **The old form contained a 250-country drop-down list; the new address fields have a "Country" box that phones fill in automatically. Every question is kept. |
| Bible School Staff Gathering | `/bible-school-staff-gathering/` | 2 photos, form (11 questions) | 32 %** | Copied (country list as above). Dates have passed (CONTENT-QUESTIONS #8). |
| Apply | `/apply/` | 6-step form (60 questions), 3 PDF forms | 50 %** | Copied (country list as above). Every question, help text and the three PDFs (liability, moral standard, burial statement) are kept. |
| References | `/references/` | form (31 questions) | 98 % | Copied. |
| Outreach Inquiry | `/outreach-inquiry/` | form (9 questions) | 96 % | Copied. |
| Bring a Team | `/bring-a-team/` | prices | 98 % | Copied. |
| About Us | `/ywam-santa-cruz/` | 6 sections, 8 photos, slider, contact form | 96 % | Copied. The photo slider is a swipeable gallery. Its "CONNECT" and "LEARN MORE" buttons linked nowhere and were left out (#20). |
| Beliefs and Values | `/beliefs-and-values/` | long text | 100 % | Copied. |
| End Bible Poverty Now | `/endbiblepovertynow/` | text, photo | 94 % | Copied. |
| Gallery | `/gallery/` | 29 photos | 64 %* | Copied. *Only the photo captions are text. Two photos were already broken on the old site (#21). |
| Donate | `/donate/` | Give button, text | 93 % | Copied. Both giving links are unchanged (below). |
| Blog | `/1131-2/` (and page 2) → `/blog/` | list of posts | 48 %*** | ***The old list printed whole posts; the new one shows a card per post linking to it. Nothing is lost. |
| Is DTS worth it? | `/is-dts-worth-it/` | post | 90 % | Copied. The WordPress comment form is gone (there were no comments). |
| Why I chose to do a DTS | `/why-i-chose-to-do-a-discipleship-training-school/` | post | 97 % | Copied (comment form as above). |

Not carried over, on purpose: the WordPress sample post "Hello world!" (`/hello-world/`), the author and category
archive pages (all forward to `/blog/`), the "Website by Lindsay Laidlaw" footer credit (#22), and the old host's
`/imunify-bot-check` page.

## Giving (unchanged)

| Where | Link | Check |
|---|---|---|
| Header "Give" button (every page, phone menu too) | `https://connect.clickandpledge.com/w/Form/e8f3c42e-ee7c-4b0e-95f2-a7db5b08c114` | identical to the old site's menu link; checked by the browser test |
| Donate page "Give" button | `https://www.ywamsanfrancisco.org/give` (with the old text about writing "YWAM Santa Cruz" in the comment) | identical; checked by the browser test |

The old site also loaded Click & Pledge's form-loader script on every page (most likely to open this same form in
a pop-up). The new site links to the form's own page instead; the form, its ID and its recipient are the same. Bringing
the pop-up back is a small change if wanted (CONTENT-QUESTIONS #27).

No campaign IDs, recipients or wording were changed. The site has no card fields; the test checks for that too.
No payment was made during testing.

## Forms

Every Gravity Form was rebuilt from the old form's own markup: the same questions, order, required marks, choices,
help text and section headings. Long forms show one step at a time, with the same step names, and check the answers
before moving on.

| Form | Page | Questions | Steps |
|---|---|---|---|
| Apply | `/apply/` | 60 | 6 |
| Staff Opportunities | `/staff-opportunities/` | 43 | 5 |
| References | `/references/` | 31 | — |
| APOSTELLO application | `/apostello-application/` | 16 | — |
| IGNITE application | `/ignite/application/` | 15 | — |
| Legacy application | `/legacyapplication/` | 14 | — |
| Bible School Staff Gathering | `/bible-school-staff-gathering/` | 11 | — |
| Outreach Inquiry | `/outreach-inquiry/` | 9 | — |
| Contact forms (APOSTELLO, Legacy, Home, About) and the "Have questions?" band | many | 3 | — |

Differences from Gravity Forms:
- **Sending.** Answers go by email to the office, through the small form service (`service/`), and are not stored
  anywhere. Gravity Forms kept a copy of every entry in the WordPress database. Spam protection: Cloudflare
  Turnstile, a hidden trap field and 5 messages per visitor per 10 minutes.
- **PDFs.** The Apply form's three PDFs (liability, moral standard, burial statement) are download links, as before.
  None of the old forms had file uploads.
- **Dates** use the device's date picker; **countries** are a text box (see above).
- **Not live yet.** The form service needs the Cloudflare and Resend accounts, and the office's approval after
  testing (docs/LAUNCH.md). Until the launch, the old site and its forms stay in use.

## Design changes (deliberate)

The look was redesigned (California coast: redwood green, sage, sea blue, sand), as requested. It doesn't copy the
old Divi theme. The Bayon headings and Sen text fonts of the old site are kept, now served from this site. The
menu groups are the same (Training, Join Us, About Us, Blogs), with Apply Now and Give always in the header. Pages
read the same top to bottom; only layout, colours and spacing changed.

## Left for the office

Alt text for 14 photos, the date and price questions, form recipients and the other items in
docs/CONTENT-QUESTIONS.md.
