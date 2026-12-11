## Context

Tasting Partner currently ships a small set of curated tasting templates: JSON files with a `templateId`, an `updatedAt` freshness marker, and a `locales` map whose values are `tasting-share` envelopes (`version`, `kind`, `payload`). Templates are instantiated by running their envelope through the same validation and sanitisation path used for shared tastings, which intentionally drops fields it does not know. The app's `Product` record and share payload currently have no place for a product URL or a tasting-level basket/cart URL.

This change lives in `javierlopezjobs-mad/general-info` as planning artifacts for a new provider-agnostic Python project with an optional CrewAI adapter, but the consuming schema lives in `javierlopezjobs-mad/tasting-party-app`. The proposal has been revised so commerce links are provider-agnostic rather than Amazon-specific: the first provider is Awin, and future providers (for example Amazon) are added as separate provider agents without changing the tasting schema.

Published tastings are no longer only files the app downloads. The proposal now defines a Cloudflare Pages catalog that serves, for every tasting, a human-readable HTML page (optimised for search engines and LLM discovery), the raw tasting JSON the app consumes, a catalog index, and a machine-readable manifest. The app syncs the manifest in the background on launch, caches what it downloads, and keeps working offline from bundled templates and the last successful cache.

## Goals / Non-Goals

**Goals:**
- Define a provider-agnostic commerce-link model shared by generated templates, template instantiation, and shared tastings.
- Define a pluggable provider interface with one adapter per provider plus an optional CrewAI agent/tool; implement Awin first.
- Define a static Cloudflare Pages catalog that publishes readable HTML, raw JSON, a catalog index, a manifest, and SEO/LLM discovery artifacts for every tasting.
- Define a non-blocking on-launch catalog sync that downloads only new/changed tastings, validates and caches them, merges them with bundled templates, and degrades gracefully offline.
- Keep the app change additive and backward compatible: existing templates and older app versions keep working.
- Produce reviewable, schema-validated tasting JSON drafts with evidence for product matches.
- Keep the implementation planning-only in this change (no code yet).

**Non-Goals:**
- Requiring CrewAI or an LLM key for the default deterministic pipeline, or implementing any app code in this change.
- Providers beyond Awin in the first version; Amazon is a later provider agent.
- Fully automated unsupervised publishing, price tracking, or an in-app catalog administration UI.
- A dynamic CMS, server-side rendering, custom analytics, or user accounts on the public pages.
- Changing ratings, nutrition handling, or other existing tasting behaviour.
- Reworking the share-link transport beyond accepting optional link fields.

## Decisions

### Decision: One provider agent/adapter behind a common interface

Define a `ProductProvider` boundary with a stable, small surface:

- `search(query, market) -> CandidateProduct[]`
- `buildProductLink(product) -> CommerceLink | null`
- `buildBasketLink(products) -> CommerceLink | null` (optional capability)

Each provider is implemented as a typed adapter, with an optional CrewAI agent/tool wrapper behind the `crew` extra. A registry/factory selects providers from configuration. The default pipeline depends on the interface, never on a concrete provider or on CrewAI.

**Why:** the proposal explicitly wants generic links with an agent per provider. Isolating each provider keeps affiliate credentials, deep-link formats, and marketplace quirks out of the tasting schema and the rest of the pipeline. Adding Amazon later becomes a new adapter, not a schema change.

**Alternatives considered:** a single Amazon-specific tool (rejected: hard-codes a marketplace and contradicts the generic-link requirement); a generic HTTP scraper with provider config (rejected: providers differ too much in auth, search, and link building).

### Decision: Provider-agnostic nested `CommerceLink` on products and payload

Model a link as `CommerceLink = { provider: string; url: string }`, carried as:

- `Product.link?: CommerceLink` for a single product
- `payload.basket?: CommerceLink` (and the matching tasting-level field) for an optional multi-item basket/cart

Field names never mention a marketplace.

**Why:** a nested object keeps `provider` and `url` together, is easy to validate, and lets the app choose a label/icon from `provider` while rendering unknown providers generically. It avoids parallel flat fields such as `amazonUrl`, `awinUrl`, `basketProvider`, and so on.

**Alternatives considered:** flat `productUrl` + `providerId` (more fields, easier to leave inconsistent); a map keyed by provider such as `links: { awin: url }` (over-generalised for the first version and harder to validate).

### Decision: Awin first, basket link is optional

Implement `AwinProvider` as the first adapter. Awin exposes affiliate deep links to merchant products but does not offer one universal multi-item cart, so `buildBasketLink` may return `null`. When it does, the app and the generated JSON degrade to individual product links.

**Why:** the first version is explicitly Awin. Treating the basket as a provider capability rather than a guaranteed field prevents the schema from promising something every provider cannot deliver.

**Alternatives considered:** generate a synthetic basket landing page (rejected for v1: extra hosting and unclear affiliate compliance); require a basket for every tasting (rejected: blocks providers without carts).

### Decision: Extend the existing share envelope instead of inventing a template-only schema

Reuse `tasting-share` envelopes for templates and add optional fields to the existing types:

- `ShareProduct.link?: CommerceLink`
- `SharePayload.basket?: CommerceLink`
- matching optional fields on `Product` and `Tasting`

No envelope version bump: the fields are optional and additive. Older app versions drop unknown fields during sanitisation, which is safe; newer versions preserve valid links and discard malformed ones.

**Why:** templates are already instantiated through the share parser, so adding fields to that path avoids a second schema and keeps one source of truth. Additive optional fields preserve compatibility without a migration.

**Alternatives considered:** a separate template schema (duplicates validation and drifts); a version bump (forces rejection paths for a purely additive change).

### Decision: Share/template parity for commerce links

When building a share payload from a tasting, include valid product links and the optional basket link. Rely on the existing compressed-link budget and JSON-attachment fallback if links make a tasting too long.

**Why:** links are public product facts, not personal content, and parity means one payload shape across templates and shares. The existing transport already handles oversized payloads gracefully.

**Alternatives considered:** exclude links from shares and keep them template-only (requires special-casing template instantiation and a separate preservation path); include links only when a flag is set (adds a mode without a clear user need yet).

**Trade-off to watch:** long affiliate URLs can push more tastings over the link budget and into the attachment fallback. If that proves noisy, the fallback is to drop `basket` from shared payloads while keeping templates intact.

### Decision: Validate and sanitise every incoming link

Preserve a link only when it is a record with a non-empty string `provider` and an `http`/`https` URL within a length cap; otherwise drop it. Never auto-fetch a received URL. The app renders a provider-appropriate label when it knows the provider and a generic label otherwise.

**Why:** link fields arrive from generated files and shared payloads, so they are untrusted input. Scheme validation prevents `javascript:`/`data:` injection; not fetching avoids turning a rendered link into an SSRF surface.

**Alternatives considered:** accept any string URL (rejected: unsafe); reject unknown providers entirely (rejected: blocks forward compatibility).

### Decision: Publish a static catalog on Cloudflare Pages with HTML, raw JSON, and a manifest

The catalog is a static site deployed to Cloudflare Pages. Every published tasting is rendered in one build from the same validated template JSON, producing:

- a human-readable HTML page at a stable, locale-aware slug (for example `/en/tastings/olive-oil-jaen/`),
- the raw tasting JSON at a parallel path (for example `/en/tastings/olive-oil-jaen.json`) for the app and for reviewers,
- links between the HTML and the JSON,
- a catalog index page listing available tastings,
- a machine-readable manifest listing each tasting's `templateId`, `updatedAt`, locales, HTML URL, JSON URL, and optional content hash,
- `sitemap.xml`, `robots.txt`, and `llms.txt`.

**Why:** one validated input rendered into every output means HTML and JSON cannot drift. Static Pages hosting is cheap and reliable, the HTML gives a direct way to review a tasting in the browser, and the raw JSON keeps the app contract explicit. A manifest lets the app discover and fetch only what changed instead of downloading everything.

**Alternatives considered:** JSON-only catalog (rejected: no SEO/LLM surface and no easy human validation); server-side rendering or a CMS (rejected: overkill for static content and outside the non-goals); client-rendered HTML (rejected: poor crawler/LLM discovery).

### Decision: HTML is optimised for search engines and LLM discovery, not just humans

Each page SHALL use semantic headings and a clear product list, a descriptive title and meta description, a canonical URL, per-locale `hreflang` alternates, Open Graph/Twitter metadata, and schema.org structured data (for example `ItemList`/`Product` with offer URLs and barcodes where available). Pages SHALL show sources and the `updatedAt` freshness marker and SHALL link to the raw JSON. Structured data and page copy MUST be derived only from the validated JSON and MUST NOT introduce ratings, nutrition, or other claims the JSON does not contain.

**Why:** readable, structured, crawlable pages serve search engines and LLM agents while still being the fastest way for a human to validate the generated content. Deriving everything from one source prevents marketing copy from drifting ahead of the actual data.

**Alternatives considered:** only meta tags without structured data (weaker discovery); rich marketing copy written separately (rejected: drifts from the data and risks fabricated claims).

### Decision: The app syncs a manifest and fetches only changed tastings

The manifest is the app's contract. On launch the app makes a background HTTPS request for the manifest, compares each entry's `updatedAt`/hash against what it already has, and downloads only new or changed JSON files. Downloaded files are validated through the existing template/share path, cached locally, and merged with the bundled templates. The app consumes manifest and JSON only; it never downloads or renders the HTML catalog pages. The sync is non-blocking, bounded by timeout and size caps, and a failure leaves bundled templates and the previous cache untouched. In the first version the lifecycle is add-and-update: entries absent from the manifest stay in the cache until overwritten, and pruning is a later decision.

**Why:** fetching only changes keeps launch cheap and resilient, while the manifest keeps the catalog from being on the app's critical path. Keeping absent entries avoids surprising removals when a catalog entry is temporarily missing.

**Alternatives considered:** download the whole catalog every launch (rejected: wasteful and flaky); bundle-only templates (rejected: requires an app update per tasting); fetch and display HTML in a WebView (rejected: the app needs data, not a page).

### Decision: Catalog input is untrusted and sync cannot corrupt local state

Treat the manifest and every downloaded file as untrusted: HTTPS only, response-size and file-count caps, timeouts, manifest shape validation, and the same sanitisation and version checks used for templates and shares. Unsupported manifest or envelope versions are skipped or rejected without touching cached or bundled templates. Publishing only ever happens after validation and review, so the catalog cannot contain an unvalidated draft.

**Why:** the catalog is a remote input that will evolve independently of app releases. Failing closed on invalid data, and never blocking startup, keeps a bad deploy from breaking the app.

**Alternatives considered:** trusting the catalog because it is first-party (rejected: a bad deploy or compromised account should not be able to corrupt the app's templates).

### Decision: Evidence and confidence gate publication

Each generated product records provider identity/URL and Open Food Facts code/URL as evidence. Low-confidence matches are flagged for human review and are not auto-published.

**Why:** generated content must not fabricate product facts, and a wrong affiliate link is worse than a missing one.

### Decision: Python stack with typed models and optional CrewAI agents

Use Pydantic models for the generated JSON and a JSON-schema check against the Tasting Partner envelope before export. The default pipeline is deterministic; optional CrewAI agents/tasks live behind the `crew` extra. Keep provider adapters thin and testable independently of CrewAI.

**Why:** typed models catch schema drift early; keeping the deterministic path separate from optional agents means generation and tests run without an LLM key or a crew.

## Risks / Trade-offs

- **Affiliate URLs inflate payload size** → keep the existing link budget and attachment fallback; monitor fallback rate; optionally drop `basket` from shares if it becomes common.
- **Awin lacks a universal basket** → make basket optional and render individual product links as the fallback.
- **Awin coverage/terms differ by country and merchant** → keep marketplace/credentials in configuration, document disclosure requirements, and review terms before production.
- **Untrusted URLs in received payloads** → restrict to `http`/`https`, cap length, never auto-fetch, and render provider labels safely.
- **Backward compatibility drift** → keep fields optional, add fixtures proving older sanitisation still works, and avoid a version bump.
- **Cross-repo spec ownership** → the app-side deltas live here as planning artifacts but must be applied and validated in `tasting-party-app` when implemented.
- **Content quality / fabrication** → require evidence fields, confidence scores, and a review gate before publication.
- **Catalog outage or a bad deploy** → make sync non-blocking, keep the last successful cache and bundled templates, and never let a failed sync alter local state.
- **HTML/JSON drift** → render every output from the same validated JSON in one build; treat the JSON as the single source of truth.
- **Structured-data or page-copy fabrication** → derive structured data and copy only from validated fields, and add golden tests that compare rendered claims to the JSON.
- **Duplicate or conflicting localized pages** → emit one canonical URL per locale, `hreflang` alternates, and a sitemap so search engines do not see competing duplicates.
- **Manifest schema evolution** → version the manifest, ignore unknown fields, and keep the app tolerant of missing optional fields.
- **Unreviewed drafts being indexed** → publish only approved drafts; use `noindex`/staging for anything not approved.
- **Launch-time network cost or privacy concerns** → keep the sync in the background, non-blocking, and limited to the manifest plus changed tastings; document exactly what is fetched.

## Migration Plan

1. **App schema first:** ship the tolerant parser/types change (accept and preserve optional `link`/`basket`, drop invalid) before any template carries links. Existing templates remain valid because the fields are optional.
2. **Catalog sync next:** ship the non-blocking manifest sync with an empty or bundled-only catalog, proving cache, merge, and offline fallback before real content exists.
3. **Publish JSON and manifest:** deploy the validated tasting JSON files and manifest to Cloudflare Pages; older app versions simply ignore the catalog.
4. **Enable HTML and discovery artifacts:** render per-tasting pages, index, sitemap, robots, `llms.txt`, and structured data from the same validated JSON, and verify them in staging.
5. **Publish last:** generate drafts with Awin links, validate the envelope, review, and publish through the chosen Cloudflare path.
6. **Rollback:** stop publishing and point the app at an empty manifest or disable sync; cached and bundled templates keep the app working. Removing catalog pages does not require an app release, and no stored-data migration is needed.

## Open Questions

- Confirm final app field names and shape (`link`/`basket` vs alternatives) with app maintainers.
- Decide whether unknown providers should be preserved and rendered generically or rejected.
- Select the Cloudflare Pages deploy mechanism (Direct Upload vs a Git-backed Pages project).
- Define the manifest schema and version, and whether entries absent from the manifest should eventually be pruned from the app cache.
- Choose the slug strategy and localized URL scheme (per-locale paths vs query/locale prefixes) and confirm canonical/`hreflang` behaviour.
- Choose the static HTML generator and whether it runs in the pipeline or a separate build step.
- Decide the `llms.txt` contents and which schema.org types best represent a tasting without implying ratings.
- Define cache headers and conditional-request behaviour (ETag/Last-Modified vs `updatedAt`/hash comparison).
- Decide how catalog tastings are surfaced relative to bundled templates in the app UI.
- Confirm Awin basket feasibility and affiliate-disclosure copy/location.
- Decide whether share/template parity is acceptable long term or links should be template-only.
- Define the confidence threshold and the review workflow for low-confidence matches.
