# CrewAI Tasting Populator

## Why

Creating high-quality tasting content for Tasting Partner currently requires manual product research, data normalization, and JSON authoring. A provider-agnostic Python workflow, with an optional CrewAI agent adapter, can automate the repetitive parts: discovering relevant products for a theme, verifying them against Open Food Facts, collecting tasting notes, and assembling a standards-compliant tasting JSON. Publishing those files to a public catalog also lets the app offer new curated tastings without shipping an app update. Each published tasting also gets a human-readable web page so its contents can be reviewed directly and discovered by search engines and LLMs.

## What Changes

- Propose a new provider-agnostic Python project (with an optional CrewAI adapter) that generates tasting JSON files compatible with the Tasting Partner tasting/template format used in `javierlopezjobs-mad/tasting-party-app`.
- Add a multi-agent pipeline that, given a tasting theme (for example, "aceites de oliva virgen de Jaén"), produces a complete tasting draft:
  - select candidate products for the theme through a pluggable product-provider layer, where each provider is a dedicated agent/adapter behind a common interface (first provider: Awin; Amazon and others added later as separate provider agents),
  - verify/match products in Open Food Facts,
  - collect product facts and tasting notes from web sources,
  - compose tasting metadata and product list,
  - validate and export a JSON file,
  - publish the validated file to a Cloudflare Pages tasting catalog.
- Create a new Cloudflare Pages site (a new public "tastings" page/project) that hosts, for every published tasting:
  - a human-readable HTML page rendered from the same validated JSON at publish time and optimised for search engines and LLM discovery (semantic content, stable canonical URLs, per-locale metadata, structured data, and a link to the raw JSON), so the tasting can be reviewed and validated directly in the browser;
  - the tasting JSON file consumed by the app;
  - a catalog index page plus a machine-readable manifest listing each tasting with its stable `templateId`, `updatedAt` freshness marker, file URL, and (optionally) a content hash, so clients can discover and fetch only what changed.
- On app launch, Tasting Partner performs a background HTTPS request to the catalog manifest to download new or updated pregenerated tastings (the app consumes the JSON, not the HTML pages), validates them through the existing template/share path, caches them locally, and merges them with the bundled templates. When the network is unavailable or the catalog is invalid, the app falls back to the bundled templates and the last successful cache.
- Define output as a template-definition JSON wrapper compatible with current Tasting Partner templates: `templateId`, `updatedAt`, and `locales` containing `tasting-share` envelopes (`version`, `kind: "tasting-share"`, `payload`).
- Include provider-agnostic product links per product and an optional tasting-level basket/cart link containing the selected products. Each link carries a `provider` identifier (first version: `awin`) and a `url`, so the app can render and route links generically without hard-coding any single marketplace. Because the current Tasting Partner share/template product schema does not include product URLs or basket URLs, this proposal requires a small schema/app change in `tasting-party-app`.

## Capabilities

### New Capabilities
- `crewai-tasting-populator`: A provider-agnostic Python project that generates theme-based tasting JSON drafts from pluggable product-provider integrations (Awin first, one adapter per provider with an optional CrewAI agent) and Open Food Facts data, enriches them with tasting notes, validates them against Tasting Partner format expectations, and publishes them to the Cloudflare Pages tasting catalog.
- `remote-tasting-catalog` (in `tasting-party-app` + Cloudflare Pages): A statically hosted catalog of published tastings with per-tasting HTML pages, a catalog index, raw JSON files, and a manifest; plus an on-launch background sync that downloads new or updated tastings, validates them, caches them locally, and merges them with bundled templates while degrading gracefully offline.

### Modified Capabilities
- `tasting-templates` (in `tasting-party-app`): Extend template/share-compatible content to carry optional provider-agnostic commerce/source links needed by generated tastings: per-product URL plus provider id and a tasting-level basket/cart URL plus provider id, while preserving backward compatibility with existing templates. Templates may now come from the bundled set or the remote catalog, with a predictable merge and fallback behaviour.
- `tasting-sharing` (in `tasting-party-app`, if shared payload parity is desired): Decide whether the new optional provider/link fields are included in share payloads/import validation; if not, template-only fields must be explicitly handled by template instantiation/sanitization.

## Impact

- **New project/codebase**: A Python project (provider adapters, tools, config, and CLI/runner, with an optional CrewAI agent layer) for tasting generation. Proposed location is a new repository or a dedicated directory; this proposal does not create that implementation.
- **New published surface**: A Cloudflare Pages catalog site that the generator deploys to, including per-tasting HTML pages, a catalog index, raw tasting JSON files, and a manifest. The HTML is rendered from the same validated JSON as the app files so the two cannot drift. Publication is optional per run and must never replace an existing published file when validation fails.
- **Public pages (SEO and LLM discovery)**:
  - Generate static, crawlable HTML for every tasting and locale with stable slugs and canonical URLs, semantic headings, a clear product list, tasting notes, sources, provider links, and the freshness marker.
  - Provide SEO/discovery artifacts: `sitemap.xml`, `robots.txt`, `llms.txt`, Open Graph/Twitter metadata, and per-locale `hreflang` alternates.
  - Embed schema.org structured data (for example `ItemList`/`Product` with offer URLs and barcodes where available) without fabricating ratings or nutrition.
  - Link each page to its raw JSON so a reviewer can compare the rendered page with the exact app payload.
- **External integrations**:
  - Pluggable product-provider layer: each provider is implemented as its own agent/adapter exposing a common interface (search/select products, build product link, optionally build basket/cart link). The first implementation targets **Awin**; additional marketplaces (for example Amazon) can be added later as separate provider agents without changing the tasting schema or downstream pipeline.
  - Awin product discovery and deep links, with affiliate/publisher configuration.
  - Basket/cart links modeled as a provider-specific capability: not every provider exposes a single multi-item cart, so the tasting-level basket link is optional and the app must degrade gracefully (for example, falling back to individual product links).
  - Open Food Facts API/search for product verification and structured product data.
  - Web search/fetch for tasting notes and descriptions, with source capture.
  - Cloudflare Pages catalog hosting: static files plus a manifest that enables discovery and conditional/updated-only downloads; the deploy mechanism (Pages Direct Upload or a Git-backed Pages project) is to be selected during implementation.
- **Tasting Partner app changes required** (in `javierlopezjobs-mad/tasting-party-app`):
  - Add a background catalog sync on app launch: fetch the manifest over HTTPS, download only new/changed tastings, validate and sanitize them through the existing template/share path, cache the results, and merge them with bundled templates. The app consumes the manifest and JSON only; the HTML pages are a human/SEO/LLM surface and are not downloaded into the app.
  - Make the merge and fallback explicit: bundled templates remain available offline, the last successful cache survives restarts, invalid or newer-format catalog files are rejected without affecting cached or bundled data, and a failed sync never blocks app startup.
  - Define catalog lifecycle semantics for the first version (add and update; whether disappearing catalog entries are removed locally or kept until overwritten) and enforce a file/manifest size cap.
  - Add optional provider-agnostic fields to template/product handling, e.g. per-product `url` plus `provider` (such as `{ provider: "awin", url }`) and a tasting-level `basketUrl` plus `basketProvider` (or nested `basket: { provider, url }`); confirm exact field names with app maintainers.
  - Update TypeScript types, sanitization, template loader, and any UI that should render "Buy" / "Open basket" actions driven by the provider id rather than a hard-coded marketplace.
  - Keep existing templates valid; unknown/optional provider/link fields must not break older app versions unless a deliberate version bump is chosen, and missing basket links must not break rendering.
  - Update OpenSpec specs and tests for template/sharing formats if link fields enter shared envelopes, and add tests for catalog fetch, cache, merge, and offline fallback.
- **Data quality/safety**:
  - Catalog responses are untrusted input: fetch over HTTPS, cap response sizes, validate the manifest and each tasting through the existing sanitisation path, and reject unsupported versions.
  - Published HTML and structured data must be generated from the validated JSON and must not introduce claims (such as ratings) that the JSON does not contain.
  - Product matches must record confidence and evidence (provider product id/URL, OFF product code/URL); low-confidence matches should be flagged for review, not silently published.
  - Generated content must avoid fabricated nutrition/rating data, matching current template constraints.
  - Affiliate/disclosure requirements and provider API/scraping terms (starting with Awin) must be reviewed before production use.
- **Non-goals (initial)**: providers beyond Awin in the first version, fully automated unsupervised publishing, automatic price tracking, an in-app catalog administration UI, a dynamic CMS or server-rendered catalog, custom analytics or user accounts on the public pages, push/live catalog updates mid-session, or modifying existing tasting ratings/persistence behavior beyond optional link fields.
