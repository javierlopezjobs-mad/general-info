## 1. App schema support (tasting-party-app)

- [ ] 1.1 Add a shared `CommerceLink` type (`provider`, `url`) and optional `link` on `Product` and optional `basket` on `Tasting`/payload types
- [ ] 1.2 Extend `ShareProduct`/`SharePayload` and `buildSharePayload`/`sharedPayloadToTasting` to keep valid `link` and `basket` fields
- [ ] 1.3 Sanitise links in `validate.ts`: require non-empty provider, `http`/`https` URL, and a length cap; drop malformed links without rejecting the tasting
- [ ] 1.4 Render provider-agnostic product and basket actions, with a generic label for unknown providers and no action when a link is absent
- [ ] 1.5 Add English and Spanish translation strings for the generic link/basket actions and labels
- [ ] 1.6 Add tests for template instantiation keeping links, share round-trips, older fixtures dropping links, and unsafe URLs being dropped

## 2. CrewAI project scaffold

- [ ] 2.1 Create the Python project structure with CrewAI, Pydantic, and pytest dependencies and configuration
- [ ] 2.2 Define Pydantic models for the template definition, `tasting-share` envelope, payload, product, and `CommerceLink`
- [ ] 2.3 Add a CLI runner that accepts theme, locale(s), provider, and output path
- [ ] 2.4 Add README usage, configuration variables, and a `.vscode/launch.json` debug entry for the runner

## 3. Provider abstraction

- [ ] 3.1 Define the `ProductProvider` interface (`search`, `buildProductLink`, optional `buildBasketLink`)
- [ ] 3.2 Add a provider registry/factory driven by configuration
- [ ] 3.3 Wire each provider to its own agent/tool without leaking provider details into the pipeline
- [ ] 3.4 Add unit tests using a fake provider that exercises the interface and missing-basket behaviour
- [ ] 3.5 Document how to add a new provider agent without changing the tasting schema

## 4. Awin provider

- [ ] 4.1 Implement the Awin adapter for authentication, product search, and deep-link generation
- [ ] 4.2 Implement optional basket/cart link generation and return no link when Awin cannot provide one
- [ ] 4.3 Add configuration for Awin credentials and target market, failing readably when credentials are missing
- [ ] 4.4 Add fixture-based tests for Awin search and link building without live network calls

## 5. Research and verification pipeline

- [ ] 5.1 Implement Open Food Facts matching with recorded evidence and a confidence score per product
- [ ] 5.2 Implement web tasting-note collection with source capture and no fabricated facts
- [ ] 5.3 Add the low-confidence review gate so flagged products are not auto-published
- [ ] 5.4 Compose per-locale `tasting-share` payloads with product links and the optional basket link

## 6. Validation, export, and publication

- [ ] 6.1 Validate the generated draft against the template envelope and `CommerceLink` rules before export
- [ ] 6.2 Ensure only accepted URL schemes and shapes are exported, dropping or rejecting unsafe links
- [ ] 6.3 Export the template-definition JSON file with `templateId`, `updatedAt`, and locale content
- [ ] 6.4 Implement optional Cloudflare publication that leaves existing files unchanged on failure
- [ ] 6.5 Document Awin terms and the required affiliate disclosure before enabling production use

## 7. Cross-repo spec sync

- [ ] 7.1 Apply the `tasting-templates` and `tasting-sharing` deltas to their specs in `tasting-party-app` and run OpenSpec validation there
- [ ] 7.2 Confirm final field names and link shape with the app maintainers and update these artifacts if they change
