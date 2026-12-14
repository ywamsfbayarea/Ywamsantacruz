# Performance: old site vs new site

Measured on December 14, 2026 with Lighthouse 12.8 (Chromium; its standard simulated "Slow 4G, mid-range phone"
for mobile and "desktop" preset), from the same machine, one run per page, minutes apart:

- **Old**: https://ywamsantacruz.com (WordPress, Divi, LiteSpeed host).
- **New**: the staging site https://ywamsfbayarea.github.io/Ywamsantacruz/ (GitHub Pages, no Cloudflare yet).

Scores are **Performance / Accessibility / Best practices / SEO**, out of 100. The goal was 95 or more in all four.

## Phone

| Page | Old scores | New scores | Main content shown (LCP) | Layout jumps (CLS) | Blocking (TBT) | Download size (KB) | Requests |
|---|---|---|---|---|---|---|---|
| Home | 61 / 70 / 96 / 92 | **100 / 100 / 100** / 66* | 10.5 s → **1.5 s** | 0 → 0 | 210 ms → 0 ms | 8,648 → **454** | 33 → 17 |
| DTS | 77 / 70 / 96 / 85 | **100 / 100 / 100** / 66* | 4.5 s → **1.2 s** | 0 → 0 | 120 ms → 0 ms | 529 → 440 | 16 → 15 |
| Apply | 65 / 90 / 96 / 92 | **98 / 100 / 100** / 66* | 12.6 s → **2.3 s** | 0 → 0 | 170 ms → 0 ms | 2,108 → **244** | 42 → 11 |
| Gallery | 75 / 82 / 96 / 92 | **95 / 100 / 100** / 66* | 4.9 s → **2.9 s** | 0 → 0 | 120 ms → 0 ms | 871 → 933 | 25 → 38 |
| Blog | 60 / 80 / 96 / 92 | **100 / 100 / 100** / 66* | 8.3 s → **1.5 s** | 0 → 0 | 270 ms → 0 ms | 1,053 → **122** | 26 → 9 |
| About Us | 76 / 83 / 96 / 92 | **100 / 100 / 100** / 66* | 4.7 s → **1.3 s** | 0 → 0 | 130 ms → 10 ms | 1,024 → **250** | 25 → 13 |
| Donate | 76 / 85 / 96 / 92 | **100 / 100 / 100** / 66* | 4.8 s → **1.4 s** | 0 → 0 | 140 ms → 0 ms | 1,493 → **124** | 14 → 9 |

## Desktop

| Page | Old scores | New scores | LCP | CLS | Download size (KB) |
|---|---|---|---|---|---|
| Home | 53 / 74 / 96 / 92 | **100 / 100 / 100** / 66* | 4.4 s → **0.5 s** | 0.214 → **0** | 10,129 → **1,229** |
| DTS | 84 / 74 / 96 / 85 | **100 / 100 / 100** / 66* | 1.9 s → **0.3 s** | 0 → 0 | 1,254 → 930 |
| Apply | 55 / 91 / 96 / 92 | **97 / 100 / 100** / 66* | 3.3 s → **1.2 s** | 0.336 → **0** | 2,169 → 1,089 |
| Gallery | 56 / 90 / 96 / 92 | **100 / 100 / 100** / 66* | 2.0 s → **0.7 s** | 1.011 → **0** | 947 → 933 |
| Blog | 74 / 88 / 96 / 92 | **100 / 100 / 100** / 66* | 2.5 s → **0.3 s** | 0.084 → **0** | 1,115 → **122** |
| About Us | 64 / 83 / 96 / 92 | **100 / 100 / 100** / 66* | 1.7 s → **0.3 s** | 1.146 → **0** | 4,885 → **594** |
| Donate | 66 / 85 / 96 / 92 | **100 / 100 / 100** / 66* | 1.5 s → **0.8 s** | 1.012 → **0** | 1,555 → **639** |

\* **SEO on staging is held at 66 on purpose**: staging tells search engines not to list it (`noindex`), so it
can't compete with the real site. That is the only SEO point it loses. The same pages built the way the live site
will be (indexing on, `https://ywamsantacruz.com` addresses) score **SEO 100 and Accessibility 100 on all 8 pages
tested** (home, DTS, Apply, Gallery, Blog, About, Donate, a blog post).

## What made the difference
- **No WordPress, plugins or page builder**: plain pages, one stylesheet (36 KB, 9 KB compressed) and one script
  (16 KB, 5 KB compressed), no jQuery and no third-party scripts. (The old site loaded Click & Pledge's script on
  every page; now the Give buttons simply link to Click & Pledge's own page.)
- **Photos**: each photo is offered in 400, 800 and 1600-pixel WebP copies and the browser takes the smallest that
  looks sharp; photos below the first screen load only when scrolled to. The old home page sent 8.6 MB to a phone;
  the new one sends 0.45 MB.
- **No layout jumps**: every photo has its size written in the page, and the fonts are self-hosted with a fallback,
  so text and photos don't jump while loading (old site: up to 1.1 CLS on desktop, i.e. the page visibly shifted).
- **Fonts**: the same Bayon and Sen fonts, served from the site itself (WOFF2, only the two files needed).
- **Accessibility**: real headings in order, labels and error messages on every form field, keyboard-friendly
  menus, enough colour contrast, described links and photo viewer controls.

## Gallery
The Gallery page is the slowest (95 on a phone) because it is 29 photos. The first row loads straight away; the
rest load as you scroll. It downloads about the same as before (933 KB vs 871 KB) but shows its first photos 2
seconds sooner and never jumps. If staff add many more photos, splitting it into albums keeps it fast.

## After the move to Cloudflare
Cloudflare adds Brotli compression, HTTP/3 and a cache close to the visitor (docs/CLOUDFLARE.md step 6). Expect the
same or slightly better numbers. Measure again after launch (docs/LAUNCH.md, step 9) with
https://pagespeed.web.dev for the home, Apply and Gallery pages and add the results here.

## How to measure again
```
npx lighthouse https://ywamsantacruz.com/ --form-factor=mobile --only-categories=performance,accessibility,best-practices,seo --view
```
or https://pagespeed.web.dev. Scores vary by a few points between runs; look at trends, not single runs.
