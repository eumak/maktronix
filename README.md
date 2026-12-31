# Maktronix V8 — Flat Static Website

This is the **directly deployable website**. There is no `dist/` or `website/` wrapper and no build step for ordinary HTML, CSS or JavaScript edits. Extract the ZIP into a review folder; `index.html` is the homepage and sibling directories hold the pages.

## Review locally
Open `index.html` in a browser. The local-preview script translates directory links to index.html only for file:// navigation. For a more accurate preview (clean URLs, no file-origin restrictions), use a local static server:
```sh
python -m http.server 8000
```
Then open http://localhost:8000. The local/staging contact submit button is disabled by JavaScript; no live submission was tested. GA4 only initializes on www.maktronix.ca with opt-in consent. Calculator and SpendIQ processing remain local. The production HTML already includes the real endpoints and indexing metadata, so do not publish an unapproved copy publicly.

## Structure
- Root index.html, assets/, product/service folders, small-business/, portfolio/, connect/, insights/, resources/, contact/, privacy/ and thank-you/ are the public site.
- CNAME, .nojekyll, robots.txt, sitemap.xml and rss.xml are present at root.
- articles/ contains Markdown originals for the Insights publisher.
- scripts/ contains optional publishing/validation tools; not needed to display the site.
- .github/workflows/acceptance.yml contains CI validation and an opt-in GitHub Pages Actions deployment path.
- There are 56 ready-to-serve HTML pages and 55 indexable production URLs (thank-you excluded).

## Editing and publishing
1. Edit HTML/CSS/JS in place. Navigation and footer are already in each HTML page; for a site-wide navigation change update the corresponding pages (new Insights pages copy the root homepage shell).
2. To publish or edit an Insights article: copy an existing articles/*.md file, set unique slug, category, date, title, description, author and draft: false; use H2/H3 headings.
3. Regenerate the article pages, related-insight blocks, sitemap and RSS only when needed (including when adding/removing routes):
```sh
python -m pip install -r requirements.txt
python scripts/publish.py
```
Publishing only rewrites generated Insights pages and explicitly marked related-insight sections, plus sitemap.xml and rss.xml. A manually maintained page is never intentionally replaced. Removing or setting an article to draft removes its marked generated page; update any manual links before publication. Baseline route tests protect the current 56-page release; intentionally retiring a protected route later requires a reviewed update to scripts/v7-routes.json.
4. Validate before committing:
```sh
python scripts/verify-release.py
```
The check runs in place and does **not** regenerate the release. Synthetic article lifecycle tests use a temporary copy, not the actual website. Python 3.12+ and Node (22+) are recommended.

## Publishing to GitHub
**Existing branch-root deployment (recommended for your current setup):** retain your GitHub Pages branch/root setting and domain configuration. Commit these flat files directly to the repository root after review, including generated articles, sitemap.xml and RSS. For ordinary edits, no build is needed. If Markdown changes, run publish.py first and commit the generated files. CI validates the committed content and flags stale generated files. Do not enable the optional deploy variable in this mode.

**Optional Markdown auto-publishing via GitHub Actions:** only if you deliberately choose GitHub Pages Source = GitHub Actions and approve production deployment, set repository Actions variable ENABLE_PAGES_DEPLOY=true. The included workflow then regenerates Insights and SEO files on the runner, validates them and deploys an isolated temporary public artifact only from the default branch (not pull requests). The artifact excludes the Markdown originals, scripts and repository metadata; no persistent dist directory is used. It does not commit generated files back into Git, so run publish.py and commit them locally too when you want the repository root/checkout to reflect those articles. Leave the variable unset for safe validation-only operation.

If hosted from the repository root, raw Markdown and scripts may themselves be publicly accessible. Do not put confidential drafts, credentials or customer data into the repository. Before replacing the existing website, inspect legacy routes (for example /pages/ from the old live site); the archive preserves all V8 routes, not unverified legacy routes. Retain or map old URLs rather than deleting them blindly.

## Before going live
Review V8 release notes, check provisional pricing, demo portfolio and privacy copy; test contact delivery and thank-you flow on the approved hostname; scan both physical printed QR codes and import vCard; validate GA4 consent/acquisition/events, actual mobile rendering, performance and accessibility; submit sitemap to Search Console after approval.

No GitHub repository or production website has been modified. The root is configured for production deployment, not a publicly hosted noindex preview. There is no automatic deployment enabled by this package alone.
