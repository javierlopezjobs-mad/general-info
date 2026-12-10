# CrewAI Tasting Populator

## Why

Creating high-quality tasting content for Tasting Partner currently requires manual product research, data normalization, and JSON authoring. A CrewAI-based workflow can automate the repetitive parts: discovering relevant products for a theme, verifying them against Open Food Facts, collecting tasting notes, and assembling a standards-compliant tasting JSON that can be published to the tasting repository.

## What Changes

- Propose a new CrewAI project that generates tasting JSON files compatible with the Tasting Partner tasting/template format used in `javierlopezjobs-mad/tasting-party-app`.
- Add a multi-agent pipeline that, given a tasting theme (for example, "aceites de oliva virgen de Jaén"), produces a complete tasting draft:
  - select candidate products for the theme through a pluggable product-provider layer, where each provider is a dedicated agent/adapter behind a common interface (first provider: Awin; Amazon and others added later as separate provider agents),
  - verify/match products in Open Food Facts,
  - collect product facts and tasting notes from web sources,
  - compose tasting metadata and product list,
  - validate and export a JSON file,
  - optionally publish/update the file in a Cloudflare-hosted repository.
- Define output as a template-definition JSON wrapper compatible with current Tasting Partner templates: `templateId`, `updatedAt`, and `locales` containing `tasting-share` envelopes (`version`, `kind: "tasting-share"`, `payload`).
- Include provider-agnostic product links per product and an optional tasting-level basket/cart link containing the selected products. Each link carries a `provider` identifier (first version: `awin`) and a `url`, so the app can render and route links generically without hard-coding any single marketplace. Because the current Tasting Partner share/template product schema does not include product URLs or basket URLs, this proposal requires a small schema/app change in `tasting-party-app`.

## Capabilities

### New Capabilities
- `crewai-tasting-populator`: A CrewAI project that generates theme-based tasting JSON drafts from pluggable product-provider integrations (Awin first, one agent per provider) and Open Food Facts data, enriches them with tasting notes, validates them against Tasting Partner format expectations, and prepares them for Cloudflare repository publication.

### Modified Capabilities
- `tasting-templates` (in `tasting-party-app`): Extend template/share-compatible content to carry optional provider-agnostic commerce/source links needed by generated tastings: per-product URL plus provider id and a tasting-level basket/cart URL plus provider id, while preserving backward compatibility with existing templates.
- `tasting-sharing` (in `tasting-party-app`, if shared payload parity is desired): Decide whether the new optional provider/link fields are included in share payloads/import validation; if not, template-only fields must be explicitly handled by template instantiation/sanitization.

## Impact

- **New project/codebase**: A Python CrewAI project (agents, tasks, tools, config, and CLI/runner) for tasting generation. Proposed location is a new repository or a dedicated directory; this proposal does not create that implementation.
- **External integrations**:
  - Pluggable product-provider layer: each provider is implemented as its own agent/adapter exposing a common interface (search/select products, build product link, optionally build basket/cart link). The first implementation targets **Awin**; additional marketplaces (for example Amazon) can be added later as separate provider agents without changing the tasting schema or downstream pipeline.
  - Awin product discovery and deep links, with affiliate/publisher configuration.
  - Basket/cart links modeled as a provider-specific capability: not every provider exposes a single multi-item cart, so the tasting-level basket link is optional and the app must degrade gracefully (for example, falling back to individual product links).
  - Open Food Facts API/search for product verification and structured product data.
  - Web search/fetch for tasting notes and descriptions, with source capture.
  - Cloudflare repository publication path (GitHub repo update, R2/KV/D1, or Pages content repo) to be selected during implementation.
- **Tasting Partner app changes required** (in `javierlopezjobs-mad/tasting-party-app`):
  - Add optional provider-agnostic fields to template/product handling, e.g. per-product `url` plus `provider` (such as `{ provider: "awin", url }`) and a tasting-level `basketUrl` plus `basketProvider` (or nested `basket: { provider, url }`); confirm exact field names with app maintainers.
  - Update TypeScript types, sanitization, template loader, and any UI that should render "Buy" / "Open basket" actions driven by the provider id rather than a hard-coded marketplace.
  - Keep existing templates valid; unknown/optional provider/link fields must not break older app versions unless a deliberate version bump is chosen, and missing basket links must not break rendering.
  - Update OpenSpec specs and tests for template/sharing formats if link fields enter shared envelopes.
- **Data quality/safety**:
  - Product matches must record confidence and evidence (provider product id/URL, OFF product code/URL); low-confidence matches should be flagged for review, not silently published.
  - Generated content must avoid fabricated nutrition/rating data, matching current template constraints.
  - Affiliate/disclosure requirements and provider API/scraping terms (starting with Awin) must be reviewed before production use.
- **Non-goals (initial)**: providers beyond Awin in the first version, fully automated unsupervised publishing, automatic price tracking, user-authored remote catalog UI, or modifying existing tasting ratings/persistence behavior beyond optional link fields.
