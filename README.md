# Maktronix V8 — Flat Static Website

**Latest refinement:** shared component templates are the single source of truth for site-wide headers, navigation and footers. Static HTML pages include generated copies for reliable indexing, clean URLs and local previews. Copyright years update automatically in the visitor's browser.

This is the **directly deployable website**. There is no `dist/` or `website/` wrapper and no build step for ordinary HTML, CSS or JavaScript edits. Extract the ZIP into a review folder; `index.html` is the homepage and sibling directories hold the pages.

## Review locally
Open `index.html` in a browser. The local-preview script translates directory links to index.html only for file:// navigation. For a more accurate preview (clean URLs, no file-origin restrictions), use a local static server:
```sh
python -m http.server 8000
```
Then open http://localhost:8000. The local/staging contact submit button is disabled by JavaScript; no live submission was tested. GA4 only initializes on www.maktronix.ca with opt-in consent. To preview the consent UI locally without sending any analytics or storing a real preference, open http://localhost:8000/?preview-consent=1. Calculator and SpendIQ processing remain local. The production HTML already includes the real endpoints and indexing metadata, so do not publish an unapproved copy publicly.

## Structure
- Root index.html, assets/, product/service folders, small-business/, portfolio/, connect/, insights/, resources/, contact/, privacy/ and thank-you/ are the public site.
- CNAME, robots.txt, sitemap.xml and rss.xml are present at root.
- components/ contains header.html (includes navigation.html), navigation.html (links and active sections), footer.html (shared footer and layout variants), and footer-context.json (route-specific variant/email subject data).
- assets/site.js updates the copyright year from the visitor’s local clock.
- articles/ contains Markdown originals for the Insights publisher.
- scripts/ contains optional publishing/validation tools; not needed to display the site.
- There are 56 ready-to-serve HTML pages and 55 indexable production URLs (thank-you excluded).

## Editing and publishing
1. Edit page-specific content in the root and route HTML files. **Do not edit generated header/navigation/footer copies by hand.** Instead edit the matching files under components/ and run:
```sh
python3 scripts/sync-components.py
```
This updates only the header and footer of affected pages, including generated Insights pages. Active navigation and relative routes are resolved automatically. No dist directory or runtime component fetch is used. The footer-context.json preserves the existing compact product/consulting footer and tailored email inquiry subjects. Use root-relative-without-leading-slash paths in templates (for example assets/site.css or erp/). The header include marker must remain in header.html. The copyright year updates without republishing; the initial 2026 value is only a no-JavaScript fallback. A current-date UI, if needed, can use a time element with data-current-date. Do not mark factual article publication dates, revision dates or historical dates with that attribute.
2. To publish or edit an Insights article: copy an existing articles/*.md file, set unique slug, category, date, title, description, author and draft: false; use H2/H3 headings. For a substantial revision, keep the original publication date and optionally set updated to the actual revision date (YYYY-MM-DD). The publisher displays the revision date, sets Article dateModified and updates the article sitemap lastmod; RSS retains the original publication date.
3. Regenerate the article pages, related-insight blocks, sitemap and RSS only when needed (including when adding/removing routes):
```sh
python3 -m pip install -r requirements.txt
python3 scripts/publish.py
```
Publishing uses the same shared templates for generated Insights pages and rewrites explicitly marked related-insight sections, plus sitemap.xml and rss.xml. A manually maintained page is never intentionally replaced. Removing or setting an article to draft removes its marked generated page; update any manual links before publication. Baseline route tests protect the current 56-page release; intentionally retiring a protected route later requires a reviewed update to scripts/v7-routes.json.
4. Validate before committing:
```sh
python3 scripts/verify-release.py
```
The check runs in place and does **not** regenerate the release. Synthetic article lifecycle tests use a temporary copy, not the actual website. The dependency list is compatible with Python 3.9; a supported newer Python and Node (22+) are recommended. The release test checks for stale component copies without changing them.

## Publishing to GitHub
**Existing branch-root deployment (recommended for your current setup):** retain your GitHub Pages branch/root setting and domain configuration. Commit these flat files directly to the repository root after review, including generated articles, sitemap.xml and RSS. For ordinary edits, no build is needed. If a shared component changes, run sync-components.py and commit the updated static HTML together with components/. If Markdown changes, run publish.py first and commit the generated files. The bundled .github/workflows/validate.yml runs validation on pull requests, main pushes and manual dispatch. It does not deploy or regenerate committed files. The included .gitignore excludes caches, not Python source; .nojekyll preserves ordinary static files. CI also installs Chromium and runs scripts/browser-test.py across all 56 pages at desktop and mobile widths, with an isolated production-host simulation for consent, contact and marketing attribution; no external requests are sent by that test. Run it locally with python -m pip install playwright==1.62.0, python -m playwright install chromium, and python scripts/browser-test.py.

**Optional Markdown auto-publishing via GitHub Actions (not enabled or bundled):** only if you deliberately choose GitHub Pages Source = GitHub Actions and approve production deployment, set repository Actions variable ENABLE_PAGES_DEPLOY=true. A configured workflow then regenerates Insights and SEO files on the runner, validates them and deploys an isolated temporary public artifact only from the default branch (not pull requests). The artifact excludes the Markdown originals, scripts and repository metadata; no persistent dist directory is used. It does not commit generated files back into Git, so run publish.py and commit them locally too when you want the repository root/checkout to reflect those articles. Leave the variable unset for safe validation-only operation.

If hosted from the repository root, raw component templates, Markdown and scripts may themselves be publicly accessible (they are excluded from the sitemap). Do not put confidential drafts, credentials or customer data into the repository. Before replacing the existing website, inspect legacy routes (for example /pages/ from the old live site); the archive preserves all V8 routes, not unverified legacy routes. Retain or map old URLs rather than deleting them blindly.

## Campaign attribution
GA4 starts only after consent on www.maktronix.ca. Printed QR destinations retain their exact original identifiers. Public marketing campaign links use explicit registered values, configured in assets/analytics.js. For example:
- LinkedIn: https://www.maktronix.ca/small-business/?utm_source=linkedin&utm_medium=organic_social&utm_campaign=maktronix_launch&utm_content=post
- PR: https://www.maktronix.ca/?utm_source=press&utm_medium=pr&utm_campaign=maktronix_launch&utm_content=press_release
- Newsletter: https://www.maktronix.ca/insights/?utm_source=newsletter&utm_medium=email&utm_campaign=insights&utm_content=newsletter

Approved sources/media and campaign/content values are defined in analytics.js. Add new public, non-personal identifiers there and test them before distributing links. Unknown, duplicate or unapproved parameters are stripped; do not put personal information in tracking parameters. Referrers are reduced to the external site origin, and SpendIQ receives neither campaigns nor referrers. Consent-denied sessions produce no GA4 events. Actual GA4 attribution, reporting and key-event configuration must be verified on the deployed version.

## Before going live
Review V8 release notes, check provisional pricing, demo portfolio and privacy copy; test contact delivery and thank-you flow on the approved hostname; scan both physical printed QR codes and import vCard; validate GA4 consent/acquisition/events, actual mobile rendering, performance and accessibility; submit sitemap to Search Console after approval.

No GitHub repository or production website has been modified. The root is configured for production deployment, not a publicly hosted noindex preview. There is no automatic deployment enabled by this package alone.
