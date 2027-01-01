# Kyungmin Lim — Personal Website

Source of the personal research portfolio for **Kyungmin Lim**, Research Scientist in Image/Video Processing and Multimodal AI (Principal Engineer, Samsung Research).

**Live site:** <https://kyungmin-lim.github.io>

The site is a single self-contained `index.html` (inline CSS and JavaScript, no build step, no framework) served directly by GitHub Pages from `main`.

## Overview

- **Hero** — introduction, affiliations, quick links (Google Scholar, GitHub, LinkedIn, email).
- **Impact bar** — 10+ years of industry & Ph.D. research, CES 2024 Innovation Award, 25 publications, 5 US patents.
- **Research** — five focus areas with project artwork: Vision-Language Model (VLM) for Desktop AI, Light Field Display, AI-Driven Image Quality Enhancement, VR Motion Sickness Mitigation, and Video Coding Standardization (H.264 → HEVC → VVC).
- **Career & Education** — career timeline, education, and technical skills.
- **Awards** — CES 2024 Innovation Award, Samsung Research awards, BK21 scholarship.
- **Publications & Patents** — filterable archive: Journal Articles (7), International Conferences (10), Domestic Conferences (8), US Patents (5), with live citation and h-index readout from Google Scholar.
- **Contact** — email (copy-to-clipboard) and social links.

Design: responsive, accessible (skip link, keyboard-navigable filters, reduced-motion support), light editorial theme with Newsreader / Inter / JetBrains Mono, scrollytelling chapter index.

## Repository structure

```text
kyungmin-lim.github.io/
├── index.html                  # v2 portfolio site (single file: HTML + inline CSS/JS)
├── favicon.ico                 # 16/32/48 multi-size icon
├── favicon-16x16.png … favicon-512x512.png  # PNG icons at 16, 32, 48, 96, 192, 512 px
├── apple-touch-icon.png        # 180×180 iOS home-screen icon (plus apple-touch-icon-precomposed.png)
├── site.webmanifest            # web app manifest (192/512 icons, theme #132238)
├── .nojekyll                   # serve files as-is (skip Jekyll processing)
├── assets/                     # project artwork used by index.html
│   ├── 01-vlm-desktop-ai.png
│   ├── 02-light-field-display.jpg
│   ├── 03-image-quality-enhancement.png
│   ├── 04-vr-motion-sickness.png
│   └── 05-video-coding-standard.png
├── data/
│   └── scholar.json            # cached Google Scholar metrics read by the page
├── scripts/
│   └── update_scholar.py       # weekly Scholar fetcher (Python stdlib only)
├── .github/workflows/
│   └── update-scholar.yml      # scheduled GitHub Action that runs the fetcher
├── archive/
│   └── v1-2025/                # complete legacy v1 site (2025), untouched
└── README.md
```

## Google Scholar sync

Citation counts and the h-index shown on the page are refreshed weekly without touching `index.html`:

1. `.github/workflows/update-scholar.yml` runs `python3 scripts/update_scholar.py` every **Monday 03:00 UTC (12:00 KST)**, and can also be started by hand via **Actions → Update Google Scholar metrics → Run workflow**.
2. The script fetches the public Google Scholar profile, writes `data/scholar.json` only when a metric actually changes (atomically, updating the `updated` date), and the workflow commits it as `github-actions[bot]` only if the file changed.
3. `index.html` reads `data/scholar.json` at load time (progressive enhancement) and displays citations rounded down to the nearest 50 (`351 → 350+`) together with the h-index. If the fetch fails or the page is opened offline / from `file://`, the embedded defaults (`350+ citations · h-index 6`) stay in place.

**Graceful fallback:** Google occasionally answers GitHub Actions runners with HTTP 429/403 or a robot-check page, and the profile HTML can change. In those cases the script exits `0` and leaves the existing `data/scholar.json` untouched (metrics are also never allowed to decrease), so the site always keeps the last known-good values and the workflow does not fail.

## Analytics

Google Analytics 4 (`G-8QTSX263BM`) is loaded via `gtag.js` at the end of `index.html`.

## Rollback

The legacy site is preserved two ways: the annotated git tag **`v1-legacy`** (commit `6c15fe20a4166de51e97accd684b4af9d82bbc46`) and a full copy under **`archive/v1-2025/`**, which is also browsable at <https://kyungmin-lim.github.io/archive/v1-2025/>.

The legacy red **KM/Lim** favicon (v1's `images/KMLim_Logo.png`) is also saved standalone as `archive/v1-2025/favicon-v1-legacy.png` (byte-identical copy).

- **Restore the legacy site instantly (one command, rewrites `main`):**

  ```sh
  git push --force origin 6c15fe20a4166de51e97accd684b4af9d82bbc46:refs/heads/main
  ```

- **Or undo the v2 launch commit without rewriting history:**

  ```sh
  git revert --no-edit <v2-launch-commit-sha> && git push origin main
  ```

## License

© 2027 Kyungmin Lim. All rights reserved.
