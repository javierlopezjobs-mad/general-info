## 1. App schema support (tasting-party-app)

- [ ] 1.1 Add a shared `CommerceLink` type (`provider`, `url`) and optional `link` on `Product` and optional `basket` on `Tasting`/payload types
- [ ] 1.2 Extend `ShareProduct`/`SharePayload` and `buildSharePayload`/`sharedPayloadToTasting` to keep valid `link` and `basket` fields
- [ ] 1.3 Sanitise links in `validate.ts`: require non-empty provider, `http`/`https` URL, and a length cap; drop malformed links without rejecting the tasting
- [ ] 1.4 Render provider-agnostic product and basket actions, with a generic label for unknown providers and no action when a link is absent
- [ ] 1.5 Add English and Spanish translation strings for the generic link/basket actions and labels
- [ ] 1.6 Add tests for template instantiation keeping links, share round-trips, older fixtures dropping links, and unsafe URLs being dropped

## 2. App remote catalog sync (tasting-party-app)

- [ ] 2.1 Define the catalog manifest schema/version and matching TypeScript types (`templateId`, `updatedAt`, locales, HTML URL, JSON URL, optional hash)
- [ ] 2.2 Implement a non-blocking background manifest fetch on launch over HTTPS with timeout, size, and file-count limits
- [ ] 2.3 Compare each manifest entry against the local cache and download only new or changed tasting JSON files
- [ ] 2.4 Validate each download through the existing template/share sanitisation path and skip unsupported manifest or envelope versions
- [ ] 2.5 Persist successfully synced tastings across restarts, merge them with bundled templates by `templateId`, and keep absent entries in the cache
- [ ] 2.6 Guarantee that a failed or invalid sync leaves cached and bundled templates unchanged and never blocks startup
- [ ] 2.7 Add tests for only-changed downloads, invalid file rejection, unsupported versions, offline fallback, restart persistence, and absent-entry retention

## 3. Project scaffold

- [x] 3.1 Create the Python project structure with Pydantic and pytest, plus an optional CrewAI extra
- [x] 3.2 Define Pydantic models for the template definition, `tasting-share` envelope, payload, product, and `CommerceLink`
- [x] 3.3 Add a CLI runner that accepts theme, locale(s), provider, and output path
- [x] 3.4 Add README usage, configuration variables, and a `.vscode/launch.json` debug entry for the runner

## 4. Provider abstraction

- [x] 4.1 Define the `ProductProvider` interface (`search`, `buildProductLink`, optional `buildBasketLink`)
- [x] 4.2 Add a provider registry/factory driven by configuration
- [x] 4.3 Provide an optional CrewAI agent/tool per provider behind the crew extra without leaking provider details into the default pipeline
- [x] 4.4 Add unit tests using a fake provider that exercises the interface and missing-basket behaviour
- [x] 4.5 Document how to add a new provider agent without changing the tasting schema

## 5. Awin provider

- [x] 5.1 Implement the Awin adapter for authentication, product search, and deep-link generation
- [x] 5.2 Implement optional basket/cart link generation and return no link when Awin cannot provide one
- [x] 5.3 Add configuration for Awin credentials and target market, failing readably when credentials are missing
- [x] 5.4 Add fixture-based tests for Awin search and link building without live network calls

## 6. Research and verification pipeline

- [x] 6.1 Implement Open Food Facts matching with recorded evidence and a confidence score per product
- [x] 6.2 Implement web tasting-note collection with source capture and no fabricated facts
- [x] 6.3 Add the low-confidence review gate so flagged products are not auto-published
- [x] 6.4 Compose per-locale `tasting-share` payloads with product links and the optional basket link

## 7. Validation, export, and publication pipeline

- [x] 7.1 Validate the generated draft against the template envelope and `CommerceLink` rules before export
- [x] 7.2 Ensure only accepted URL schemes and shapes are exported, dropping or rejecting unsafe links
- [x] 7.3 Export the template-definition JSON file with `templateId`, `updatedAt`, and locale content
- [x] 7.4 Publish only validated and review-approved tastings, and leave existing published files unchanged on failure
- [x] 7.5 Document Awin terms and the required affiliate disclosure before enabling production use

## 8. Cloudflare Pages catalog (HTML, SEO, LLM discovery)

- [x] 8.1 Select the static build/deploy mechanism (Pages Direct Upload or a Git-backed Pages project)
- [x] 8.2 Generate a human-readable HTML page and raw JSON file for every approved tasting and locale, with stable locale-aware slugs
- [x] 8.3 Generate the catalog index page and the manifest (`templateId`, `updatedAt`, locales, HTML URL, JSON URL, optional hash)
- [x] 8.4 Add SEO metadata: title, meta description, canonical URLs, per-locale `hreflang`, Open Graph/Twitter, `sitemap.xml`, and `robots.txt`
- [x] 8.5 Add LLM discovery: `llms.txt`, semantic headings, readable product/notes/sources sections, links to raw JSON, and JSON-LD (`ItemList`/`Product` with offer URLs and barcodes where available)
- [x] 8.6 Add tests or golden checks that rendered copy and structured data match the validated JSON and never introduce ratings or nutrition it does not contain
- [x] 8.7 Ensure unapproved drafts are not published/indexable (`noindex` or staging) and that HTML and JSON are generated from one build input

## 9. Cross-repo spec sync

- [ ] 9.1 Apply the `tasting-templates`, `tasting-sharing`, and `remote-tasting-catalog` deltas to their specs in `tasting-party-app` and run OpenSpec validation there
- [ ] 9.2 Confirm final field names, manifest shape, and URL/slug conventions with the app maintainers and update these artifacts if they change
