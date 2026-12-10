## Context

Tasting Partner currently ships a small set of curated tasting templates: JSON files with a `templateId`, an `updatedAt` freshness marker, and a `locales` map whose values are `tasting-share` envelopes (`version`, `kind`, `payload`). Templates are instantiated by running their envelope through the same validation and sanitisation path used for shared tastings, which intentionally drops fields it does not know. The app's `Product` record and share payload currently have no place for a product URL or a tasting-level basket/cart URL.

This change lives in `javierlopezjobs-mad/general-info` as planning artifacts for a new CrewAI project, but the consuming schema lives in `javierlopezjobs-mad/tasting-party-app`. The proposal has been revised so commerce links are provider-agnostic rather than Amazon-specific: the first provider is Awin, and future providers (for example Amazon) are added as separate provider agents without changing the tasting schema.

## Goals / Non-Goals

**Goals:**
- Define a provider-agnostic commerce-link model shared by generated templates, template instantiation, and shared tastings.
- Define a pluggable provider interface with one agent/adapter per provider; implement Awin first.
- Keep the app change additive and backward compatible: existing templates and older app versions keep working.
- Produce reviewable, schema-validated tasting JSON drafts with evidence for product matches.
- Keep the implementation planning-only in this change (no code yet).

**Non-Goals:**
- Implementing the CrewAI project or any app code in this change.
- Providers beyond Awin in the first version; Amazon is a later provider agent.
- Fully automated unsupervised publishing, price tracking, or a remote catalog UI.
- Changing ratings, nutrition handling, or other existing tasting behaviour.
- Reworking the share-link transport beyond accepting optional link fields.

## Decisions

### Decision: One provider agent/adapter behind a common interface

Define a `ProductProvider` boundary with a stable, small surface:

- `search(query, market) -> CandidateProduct[]`
- `buildProductLink(product) -> CommerceLink | null`
- `buildBasketLink(products) -> CommerceLink | null` (optional capability)

Each provider is implemented as its own CrewAI agent/tool plus a typed adapter. A registry/factory selects providers from configuration. The pipeline depends on the interface, never on a concrete provider.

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

### Decision: Evidence and confidence gate publication

Each generated product records provider identity/URL and Open Food Facts code/URL as evidence. Low-confidence matches are flagged for human review and are not auto-published.

**Why:** generated content must not fabricate product facts, and a wrong affiliate link is worse than a missing one.

### Decision: Python/CrewAI stack with typed models and schema validation

Use CrewAI for agents/tasks, Pydantic models for the generated JSON, and a JSON-schema check against the Tasting Partner envelope before export. Keep provider adapters thin and testable independently of CrewAI.

**Why:** typed models catch schema drift early; keeping adapters separate lets them be unit-tested without running a full crew.

## Risks / Trade-offs

- **Affiliate URLs inflate payload size** → keep the existing link budget and attachment fallback; monitor fallback rate; optionally drop `basket` from shares if it becomes common.
- **Awin lacks a universal basket** → make basket optional and render individual product links as the fallback.
- **Awin coverage/terms differ by country and merchant** → keep marketplace/credentials in configuration, document disclosure requirements, and review terms before production.
- **Untrusted URLs in received payloads** → restrict to `http`/`https`, cap length, never auto-fetch, and render provider labels safely.
- **Backward compatibility drift** → keep fields optional, add fixtures proving older sanitisation still works, and avoid a version bump.
- **Cross-repo spec ownership** → the app-side deltas live here as planning artifacts but must be applied and validated in `tasting-party-app` when implemented.
- **Content quality / fabrication** → require evidence fields, confidence scores, and a review gate before publication.

## Migration Plan

1. **App first:** ship the tolerant parser/types change (accept and preserve optional `link`/`basket`, drop invalid) before any template carries links. Existing templates remain valid because the fields are optional.
2. **Templates second:** publish templates that include links; older app versions ignore them, newer versions use them.
3. **CrewAI last:** generate drafts with Awin links, validate the envelope, and publish through the chosen Cloudflare path only after review.
4. **Rollback:** remove link fields from templates; the app keeps working because it treats them as optional. No stored-data migration is needed.

## Open Questions

- Confirm final app field names and shape (`link`/`basket` vs alternatives) with app maintainers.
- Decide whether unknown providers should be preserved and rendered generically or rejected.
- Select the Cloudflare publication path (GitHub repo update, R2/KV/D1, or Pages content repo).
- Confirm Awin basket feasibility and affiliate-disclosure copy/location.
- Decide whether share/template parity is acceptable long term or links should be template-only.
- Define the confidence threshold and the review workflow for low-confidence matches.
