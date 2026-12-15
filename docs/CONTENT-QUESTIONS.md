# Content questions for the YWAM Santa Cruz office

The new site carries every word, date, price and donation link **exactly as the old site had them**. Nothing below has
been changed, because ministry information, dates, prices and giving instructions need your approval. Each item is
something that looked out of date or inconsistent while copying (today: December 14, 2026). Please answer each one,
then an editor can make the change in **Admin** (or tell the developer).

## Dates and prices

| # | Page | What the site says now | Question |
|---|---|---|---|
| 1 | `/dts/` | "Fall: Sept 14th – Feb 14th, **2026**" | The year looks wrong (a fall school can't end in Feb of the same year). Is this Sept 14 2026 – Feb 14 2027? Is it still taking applicants? |
| 2 | `/dts/` | "Spring: April 5th – Sept 5th, 2027" | The home page and the Apply form list **June 2027** and **September 2027** DTS instead. Which DTS dates are current? **Answered Dec 15 2026:** DTS June 19 – Nov 21, 2027 and Sept 25, 2027 – Feb 27, 2028 (now on the site). |
| 3 | `/` (home) | "SUMMER DTS 2027 June 19th" | Confirm (and the end date, if you'd like it shown). **Answered:** June 19 – Nov 21, 2027. |
| 4 | `/apply/` | School choices: "Discipleship Training School (June 2027)", "Discipleship Training School (September 2027)", "CBCC (March 2027)" | Confirm the list. Is "CBCC" the same as the Bible Core Course (BCC) page? **Dates answered Dec 15 2026:** BCC March 20 – June 11, 2027 and Sept 25 – Dec 17, 2027 (now on the site). "BCC (September 2027)" was added to the Apply form on request (Dec 15 2026). |
| 5 | `/biblecorecourse/` | "Lecture $4200" | Same figure as the DTS lecture fee. Is it the BCC price? Is there an outreach fee? |
| 6 | `/biblecorecourse/` | "September: September 14th – December 11th, 2026 / January: January 5th – March 27th 2027" | The September session has finished. Remove it, and add the next dates? |
| 7 | `/apostello/` | Nov 13–15 (no year), "$285/ camper $250 before August 31st", apply by Oct 15 | Which year? If it was November 2026, it has passed: new dates, or hide until announced? |
| 8 | `/bible-school-staff-gathering/` | "Dates: October 23-26, 2026", "$180 USD" | This has passed. Next gathering's dates, or say "dates coming soon"? |
| 9 | `/dts/` | A countdown to 2026-09-14 | It has passed, so the new site hides it automatically. Give a new date to show it again. |
| 10 | `/ignite/` | July 11–23 2027, $1,000, "Early Bird discount: $75 off if you apply before May 16th" | Confirm (year of the early-bird date is not stated). |
| 11 | `/legacy/` | July 11–23 2027, $1,250 + airfare; children $1,000 / $900 / $800 / $700 | Confirm. (The old page spells "Airfaire" once; fix the typo?) |
| 12 | `/bring-a-team/` | $375 per week, $150 per weekend, $25 per day for YWAM teams | Confirm still current. |

**Program cards with dates and prices.** The new site has a "Schools & dates" list (Admin → Schools & dates) that can
show each school as a card with its next session, cost and an Apply button, and hide sessions automatically once they
have started. It is filled in with the figures above but **switched off (hidden)** until you confirm them. Once
confirmed, an editor un-ticks "hidden" and adds a **Schools** block to the Training page (or any page) where the
cards should appear.

## Forms

| # | Question |
|---|---|
| 13 | **Who should receive each form?** On WordPress, Gravity Forms sent them to addresses set inside WordPress, which can't be seen from outside. The new site sends every form to one address set in Admin → Settings → Form emails (now `ywamsantacruz@gmail.com`, the address shown on the site). Should applications, references, staff applications and outreach inquiries go to different people? |
| 14 | The application forms ask about health, mental health, criminal history and details of minors. The new site emails these and **stores nothing**. Is email to the office's mailbox acceptable for this information, or should applications keep going to another system? (See docs/LAUNCH.md, "Forms".) |
| 15 | The old Apply form linked three PDFs (health form, etc.). They are copied to the new site at the same names. Are they the current versions? |
| 16 | Did the old Apply form take an application fee online? None was found in the public pages; please confirm there is no payment step to recreate. |

## Smaller items

| # | Page | Item |
|---|---|---|
| 17 | `/ignite/` | The page title (browser tab and Google) is "Ignite New", copied from the old site. Change it to "IGNITE"? |
| 18 | `/dts/` | WordPress called this page "Discipleship Training School **Secondary**" and also had a page with the same content. Only one is kept (at `/dts/`). **Redesign update:** `/dts/` now shows the full DTS page (the old home page content); the "Secondary" page is kept unpublished in `content/pages/dts-secondary.json`. Fine? |
| 19 | `/join-us/` | A "PBJ&J" button linked nowhere ("#"). It was left out. What should it link to? |
| 20 | `/ywam-santa-cruz/` | Slider buttons "CONNECT" and "LEARN MORE" linked nowhere. Left out. Links? |
| 21 | `/gallery/` | Two photos (`Santa-Cruz_12.jpeg`, `Santa-Cruz_13.jpeg`) were already missing on the old site (404). Replace or skip? |
| 22 | all | The old footer said "Website by Lindsay Laidlaw". The new footer doesn't credit a designer. Add a credit back? |
| 23 | `/` and others | **14 photos have no description (alt text)** for blind visitors: 4 on About Us, 4 on Home, 4 on DTS, 1 on IGNITE, 1 on Bible School Staff Gathering. Please write a short description for each (Admin → the page → the photo → "Describe the photo… (alt text)"). We didn't invent them. |
| 24 | all | Social media: the old site had no social links. Add Instagram / Facebook / YouTube addresses? (Admin → Menu & footer → Social.) |
| 25 | `/donate/` | The page's Give button goes to **ywamsanfrancisco.org/give**, and the text says you're partnered with YWAM San Francisco ("put YWAM Santa Cruz in the comment"). The header "Give" button goes to the Click & Pledge form. Both are kept exactly. Is that still right? |
| 27 | all | The old site loaded Click & Pledge's form-loader script (form `e8f3c42e-…`, "YWAM Santa Cruz") on every page, which most likely opened the Give form in a pop-up over the page. The new site's Give button opens **the same form** on Click & Pledge's own secure page (a new tab is not used, so the back button returns to the site). Is that fine, or do you want the pop-up back? It means loading Click & Pledge's script on every page (slower; a third party on every page). |
| 26 | blog | The WordPress sample post "Hello world!" was not copied (its address now leads to the blog). OK? |

## Redesign wording

The 2026 redesign added some new headings and short linking text. The full list that needs approval is in [REDESIGN.md](REDESIGN.md#new-wording-that-needs-approval).
