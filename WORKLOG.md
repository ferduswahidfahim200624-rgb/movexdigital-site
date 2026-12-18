# MoveX Digital — Work Log

## 2026-12-18 — Work page hero image integration

**Request:** The reception illustration on the Work page looked like a separate image/card pasted on top of the page. The illustration needed to blend into the hero composition.

### What changed

- Prepared a transparent-background cutout of the existing MoveX Digital reception illustration, retaining the building, room artwork, and service labels.
- Added `assets/movex-work-hero-cutout.svg`. The SVG carries an embedded transparent WebP image so the asset can be managed through GitHub's text-file API.
- Updated the Work page hero image reference to use the cutout. Removed the panel treatment and the multiply/radial image mask so the transparent edges sit directly over the page background.
- Kept the existing Work hero copy, service-room tags, logos, branding, and layout.

### Publish record

- Repository: `ferduswahidfahim200624-rgb/movexdigital-site`, branch `main`.
- GitHub commits: `b6fd225` (cutout asset), `59f5125` (Work page integration).
- GitHub Pages workflow run **121** completed successfully.
- Live page: <https://movexagency.com/work/>.
- Handoff note added as `WORKLOG.md` in commit `796f92e`; README handoff link added in `f58dacb` (Pages workflow run **123** succeeded).

### Local project state

- The matching hero source and overrides are in `work.html`; local cutout assets are in `assets/`.
- This log is the handoff note for future Codex/Gemini sessions. Read it before changing the Work hero.
- The local `repo-publish` working tree already contains other uncommitted project edits. Check `git status` before editing or publishing. Do not reset, clean, or stage unrelated changes. The deployed GitHub `main` branch is authoritative for the live page.

### Next-session handoff

1. Read this file and inspect `git status`/recent commits first.
2. Preserve the transparent hero asset and the no-card/no-mask styling unless the user requests another design.
3. After a GitHub update, wait for the GitHub Pages deployment to succeed and verify the live route. Cloudflare may briefly serve cached HTML; use a cache-busting query while checking.
4. Never store passwords, verification codes, API keys, or other secrets in this file.
