# The 2026 redesign

This document covers the redesign of the migrated site into a story-led, recruitment-focused site, done on the same code and the same hosting. It lists:

- what changed and where;
- what was **not** built, and why;
- the new wording that needs the ministry's approval;
- how to undo the redesign.

**Preview:** the redesign is on the staging site, https://ywamsfbayarea.github.io/Ywamsantacruz/ (not indexed by search engines).

**Not touched:** the live site (ywamsantacruz.com), DNS, the domain, the hosting account, the donation links and the form workflows.

## Restore point

Everything before the redesign is commit **`e43189e`** on the `claude/ywam-santa-cruz-migration-iydlqx` branch.

To go back, revert the redesign commits or reset a branch to that commit. A git tag (`pre-redesign-2026-12-15`) was made locally, but this environment can only push the working branch, so the commit is the restore point.

## What changed

### Design system

The brand is unchanged:

- Colours: redwood, sage, sea, aqua accent and sand.
- Fonts: Bayon for headings and Sen for text, both self-hosted.
- The logo and the existing photos. No stock photos and no generated images.

These pieces were added:

- **Story blocks** that staff can edit in Admin → Pages:

  | Block | What it does |
  |---|---|
  | Full-screen opening | Cross-fading photos, a pause button and a scroll hint |
  | Chapter heading | A large outlined number, a label, a heading and text |
  | Tile grid | A bento grid of large, wide, tall and small tiles |
  | Journey | Steps with a photo that stays in view and changes, plus a progress line |
  | Sideways cards | A row of cards you swipe or scroll sideways |
  | Questions & answers | Opens and closes; given to Google as an FAQ |
  | Filterable cards | Cards with filter buttons |
  | Find-your-fit questions | A short quiz that suggests matching programs |
  | Checklist | Saved in the visitor's browser only |
  | Photo and words | A photo beside text, with key facts |
  | Key facts | Labelled values in a row |
  | Numbered steps | Steps in a numbered row |
  | Closing call to action | A final message with buttons |
  | Latest stories | The newest blog posts as a magazine spread |
  | Points with photos | Short points, each with a photo |

- **Menu**: Discover / Training & DTS / Volunteer / Ministries / Stories, plus **Give** and **Apply Now**.
  - On wide screens each menu opens a panel of links with a one-line description and a photo panel.
  - On phones the menu fills the screen with large type.
  - Descriptions, panel photos and intros are edited in Admin → Menu & footer.
- **Header**: glass (blurred) once the page scrolls; transparent over the opening photos.
- **Site search** (magnifier, or press `/`): searches every page's words from an index built with the site. No outside service is used.
- **Apply Now bar** fixed to the bottom of phone screens. It steps aside at the footer and while someone is filling in a form.
- **Motion**:
  - Headlines rise in line by line.
  - Photos slowly zoom, and cards fade up as they come into view.
  - Pages cross-fade in browsers that support view transitions.
  - With a mouse, buttons are drawn slightly toward the pointer and cards lean a little.
  - All of this is off for visitors who ask their device for less motion. The opening photos then stay still.

### Pages

| Address | What it is now |
|---|---|
| `/` | **New home page**: a journey in chapters. It opens with "Know God. Make Him Known." and three buttons, then: Discover → calling → discipleship (DTS) → training (tile grid) → serve locally → global missions → real stories → life in Santa Cruz → next steps → a closing call to action and the contact form. |
| `/dts/` | **The DTS page.** It holds everything that was on the old home page (the old site's home page *was* the DTS page): what DTS is, the two phases, the tracks, upcoming school, cost, the Touch Base form, the photos and "A part of something greater". It is now told as an 8-step journey (Discover → Apply → Prepare → Arrive → Learn → Serve → Outreach → Graduate) with key facts and an FAQ. |
| `/training/` | **Program explorer**: every program and DTS track with filters (length, focus), facts as published, and key dates. |
| `/join-us/` | **Find your place to serve**: filters for time and who is coming. Only real opportunities are listed: Alabaster Worship, the three Bring a Team options, Join Staff, End Bible Poverty Now and the Acts 2:42 Gathering. It also has the outreach list and how a team visit works. |
| `/life-in-santa-cruz/` | **New.** Why YWAM Santa Cruz, where the base is (address and map), community life and photos, all from wording already on the site. |
| `/find-your-fit/` | **New.** Four questions that suggest programs and ways to serve. The page says it is a simple guide, "not a word from God". |
| `/apply/` | Now opens with the steps, a "what you'll need" checklist with the three forms to sign, and an FAQ, then the **same application form** as before. |
| `/donate/` | Redesigned around the **same Give link** (ywamsanfrancisco.org/give) and the same instructions, plus other ways to help. |
| `/blog/` | The newest post is shown large, magazine style. |

All other pages keep their content. They pick up the new menu, type, buttons, search and footer.

The old site's second DTS page (`/dts/`, "Discipleship Training School Secondary") had its own dates and an expired countdown. It is kept in the repository as `content/pages/dts-secondary.json` with `hidden: true`, so it is not published. Its address now shows the full DTS page.

### Fixes found along the way

- The last button of the **Apply**, **Staff Opportunities** and **References** forms said **"Previous"**, an artefact of the WordPress import. It now says "Submit".
- Links that pointed at `/` for DTS (Training tiles, About Us, the 404 page and `schools.json`) now point at `/dts/`.

## What was not built, and why

| Asked for | Status |
|---|---|
| **ElevenLabs** narration, voice guide, audio stories, image or video generation | **Not available.** No ElevenLabs account or API key is connected to this project, and none is in the environment. The brief's fallback was followed: the existing photos and CSS motion carry the experience. No audio plays by itself, no voices were cloned and nothing was generated. To add audio stories later, see "Adding audio later" below. |
| AI-generated photos or video | **Not done**, by design: the brief forbids fake photos of students, and only the ministry's own photos are used. |
| Spanish (EN/ES) | **Not built.** There are no verified Spanish translations. Machine translation would be unverified ministry text. |
| Light/dark switch | **Not built.** It would double the design work for little recruitment value ("don't add features merely to increase the feature count"). Dark chapters are used inside pages instead. |
| Events calendar and countdowns | **Kept off.** The site can show them (the countdown block and `schools.json` dates), but the dates have conflicts (see docs/CONTENT-QUESTIONS.md #1–#5), and all schools in Admin → Schools are hidden until confirmed. A countdown to an unconfirmed date would be misleading. The training page lists the **published** dates as plain text instead. |
| Newsletter sign-up | **Not built.** There is no newsletter service to sign people up to. Once one exists (e.g. Mailchimp's embed, or a form that emails the team), it can be added. |
| Prayer requests | **Not built.** The existing form service could carry a prayer-request form (it emails the team and stores nothing), but whether to offer one, and who answers it, is a ministry decision. |
| Downloadable info pack | **Not built.** No brochure exists. The three application PDFs are linked from /apply/. |
| Video | No ministry videos are known. The video block (YouTube or Vimeo, privacy-enhanced) is ready in the admin. |
| Analytics on application clicks, forms and volunteer inquiries | **Built, off until configured.** Clicks to apply, give and volunteer pages, form sends, quiz results and finder filters are sent as events **only if** a Google Analytics 4 ID is set in Admin → Settings. Nothing personal is sent: only the event name, the page and the link. Cloudflare Web Analytics (cookie-free) can be turned on with its token in the same place, but it does not record events. |
| "Urgency" messages | None. There are no countdown banners and no "spots filling fast" messages. |

### Adding audio later (if the ministry wants it)

- Use **recorded** student or staff stories, with each speaker's permission, or an ElevenLabs *stock* voice reading approved text. Never clone a real person's voice without their written consent.
- Upload the audio files and add them with an `<audio controls>` element. Audio must never play automatically.
- Publish a transcript next to each recording (needed for accessibility).
- Any API key must stay in the Cloudflare Worker's secrets, never in this public repository. Put a spending cap on the ElevenLabs account.

## New wording that needs approval

Facts (dates, prices, program descriptions, addresses) were **copied from the existing pages** and not changed. The short connecting lines below are **new**. Please approve them or change them in the admin.

| Where | New wording |
|---|---|
| Home, opening | "Know God. Make Him Known." / "Discover your purpose. Grow in your faith. Live on mission." (from the brief). Buttons: "Become a Student", "Explore DTS", "Volunteer With Us". |
| Home, chapter 02 | "Discover your calling" and "Answer four quick questions and we'll point you to the programs and ways to serve that fit your season." |
| Home, chapter 04 | "Training for every season" and "From a weekend retreat to six months of discipleship and outreach, every program is built to help you know God and make Him known." |
| Home, chapter 06 | "Legacy brings individuals and families too: four days of training in Santa Cruz, then one week overseas." |
| Home, chapter 07 | "In their own words" and "Stories from our community about life, faith and DTS." |
| Home, chapter 08 | "YWAM Santa Cruz is nestled in the scenic Redwoods of California, in the Santa Cruz Mountains." (from the Acts 2:42 page) |
| Home, chapters 09–10 | "Three simple steps" (Find your fit / Talk with us / Apply or plan your outreach); "Live on mission." and "Apply for a school, serve with us, or help send others." |
| DTS journey | The step texts for **Apply**, **Prepare**, **Arrive** and **Graduate** describe the application form, the three forms and the base. "Graduate" says: "Outreach completes your DTS. From there, keep growing: go deeper in Scripture with the Biblical Core Course, or serve with us on staff." Please check that this is how you describe the end of a DTS. |
| DTS FAQ | The answers repeat the page's facts. "Outreach phase (2–3 months)" comes from the About page. |
| Training | "Find your program"; the note "Dates and costs are as published by each program; contact us to confirm before you book travel." The filter words (Discipleship, Bible study, Outreach, Ages 13–17, Families) are our grouping. |
| Join Us | "Every way to serve with us"; the steps "Tell us about your team / We confirm your outreach / Serve together"; "Not sure where to start?" |
| Find Your Fit | The questions, answers and result summaries; the note "This is a simple guide based on your answers, not a word from God…". **Please check which answers point to which programs** (Admin → Find Your Fit → the questions block). |
| Apply | "Four steps", the checklist items (taken from the application's own questions) and the FAQ answers (from the form and the References page). |
| Donate | "Help send students to the nations and serve Santa Cruz County"; "Giving happens on the secure giving site; this website never asks for card details." |
| Menu | The one-line descriptions under each menu link, and the three panel intros (two are sentences from existing pages). |
| Photos | Alt text (photo descriptions for blind visitors) on the new blocks was written from what each photo shows, without naming people or places that can't be seen. Please correct any that are wrong. |

## Checks

| Check | Result |
|---|---|
| Browser test (`tools/test_browser.mjs`) | **89 passed** in Chromium and in WebKit (Safari's engine). It covers every page at phone and desktop sizes, plus the menu panel, search, finder filters, the quiz, the remembered checklist, the journey, the FAQ, the phone Apply bar and reduced motion. |
| Site and link checks | `check_site.py` (32 pages, 0 errors); `check_links.py` (0 missing targets); `url_map.py` (43 old addresses, 0 problems). |
| Form service tests | 92 checks passed. |
| Screenshots | Every redesigned page checked at **390 px** (phone), **768 px** (tablet) and **1366 px** (desktop). No page scrolls sideways. |
| Lighthouse (phone, production-mode build on a local server without compression) | Performance, accessibility, best practices and SEO for each page are in the table below. |

| Page | Performance | Accessibility | Best practices | SEO |
|---|---|---|---|---|
| Home | 96 | 100 | 100 | 100 |
| DTS | 95 | 100 | 100 | 100 |
| Training | 96 | 100 | 100 | 100 |
| Find Your Fit | 98 | 100 | 100 | 100 |
| Join Us | 96 | 100 | 100 | 100 |
| Apply | 93 | 100 | 100 | 100 |
| Donate | 96 | 100 | 100 | 100 |
| Blog | 98 | 100 | 100 | 100 |
| About | 97 | 100 | 100 | 100 |
| Life in Santa Cruz | 94 | 100 | 100 | 100 |
| Legacy | 98 | 100 | 100 | 100 |

Desktop: Home 99, DTS 99, Training 100 performance (every other score 100). Large photos are now also served as full-size WebP copies, which cut the DTS page from 4.8 MB to 3.0 MB on desktop.

### On the real preview (staging), phone, Dec 15 2026

| Page | Performance | Accessibility | Best practices | SEO* |
|---|---|---|---|---|
| Home | 100 | 100 | 100 | 66 |
| DTS | 100 | 100 | 100 | 66 |
| Life in Santa Cruz | 98 | 100 | 100 | 66 |
| Training | 100 | 100 | 100 | 66 |
| Find Your Fit | 100 | 100 | 100 | 66 |
| Join Us | 100 | 100 | 100 | 66 |
| Apply | 98 | 100 | 100 | 66 |
| Donate | 100 | 100 | 100 | 66 |

\*SEO is 66 on staging only because the preview is deliberately hidden from search engines (the single failing check is "Page is blocked from indexing"). The production build drops that block and scored 100 above. Largest image appears in 1.6–2.3 s; no layout shift.

## Accessibility notes (WCAG 2.2 AA)

- **Opening photos**: they change every 6 s and have a pause button (2.2.2 Pause, Stop, Hide). They stop for reduced-motion users and when the tab is hidden.
- **Interactive blocks**:
  - Every interactive block works with the keyboard.
  - Filters are buttons with `aria-pressed`.
  - The quiz is a real form of radio buttons.
  - Results and counts are announced.
  - FAQ items use native `details`/`summary`.
  - Search is a modal dialog that returns focus when it closes.
- **Without JavaScript**: every block still shows its content. Finder cards all show, quiz results all show, and journey steps are a list.
- **Colour contrast**: text stays on the AA-checked brand colours. Text over photos sits on a darkened layer.
- **Targets**: at least 44 px for buttons, filter chips, menu links and checklist rows.
