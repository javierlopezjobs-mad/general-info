# CrewAI Tasting Populator

## Why

Creating high-quality tasting content for Tasting Partner currently requires manual product research, data normalization, and JSON authoring. A CrewAI-based workflow can automate the repetitive parts: discovering relevant products for a theme, verifying them against Open Food Facts, collecting tasting notes, and assembling a standards-compliant tasting JSON that can be published to the tasting repository.

## What Changes

- Propose a new CrewAI project that generates tasting JSON files compatible with the Tasting Partner tasting/template format used in `javierlopezjobs-mad/tasting-party-app`.
- Add a multi-agent pipeline that, given a tasting theme (for example, "aceites de oliva virgen de Jaén"), produces a complete tasting draft:
  - research/select candidate products on Amazon for the requested country marketplace (default `amazon.es`),
  - verify/match products in Open Food Facts,
  - collect product facts and tasting notes from web sources,
  - compose tasting metadata and product list,
  - validate and export a JSON file,
  - optionally publish/update the file in a Cloudflare-hosted repository.
- Define output as a template-definition JSON wrapper compatible with current Tasting Partner templates: `templateId`, `updatedAt`, and `locales` containing `tasting-share` envelopes (`version`, `kind: "tasting-share"`, `payload`).
- Include Amazon product links per product and a tasting-level Amazon basket/cart link containing all selected products. Because the current Tasting Partner share/template product schema does not include product URLs or basket URLs, this proposal requires a small schema/app change in `tasting-party-app`.

## Capabilities

### New Capabilities
- `crewai-tasting-populator`: A CrewAI project that generates theme-based tasting JSON drafts from Amazon and Open Food Facts data, enriches them with tasting notes, validates them against Tasting Partner format expectations, and prepares them for Cloudflare repository publication.

### Modified Capabilities
- `tasting-templates` (in `tasting-party-app`): Extend template/share-compatible content to carry optional commerce/source links needed by generated tastings: per-product Amazon URL and tasting-level Amazon basket URL, while preserving backward compatibility with existing templates.
- `tasting-sharing` (in `tasting-party-app`, if shared payload parity is desired): Decide whether new optional link fields are included in share payloads/import validation; if not, template-only fields must be explicitly handled by template instantiation/sanitization.

## Impact

- **New project/codebase**: A Python CrewAI project (agents, tasks, tools, config, and CLI/runner) for tasting generation. Proposed location is a new repository or a dedicated directory; this proposal does not create that implementation.
- **External integrations**:
  - Amazon marketplace product discovery and product links (`amazon.es` by default, configurable by country/domain).
  - Amazon multi-item cart link generation using the Add to Cart form format (`https://www.amazon.<domain>/gp/aws/cart/add.html?ASIN.1=...&Quantity.1=...&AssociateTag=...`), with affiliate tag configuration when required.
  - Open Food Facts API/search for product verification and structured product data.
  - Web search/fetch for tasting notes and descriptions, with source capture.
  - Cloudflare repository publication path (GitHub repo update, R2/KV/D1, or Pages content repo) to be selected during implementation.
- **Tasting Partner app changes required** (in `javierlopezjobs-mad/tasting-party-app`):
  - Add optional fields to template/product handling, e.g. `amazonUrl` on products and `amazonBasketUrl`/`basketUrl` on payload/template metadata; confirm exact field names with app maintainers.
  - Update TypeScript types, sanitization, template loader, and any UI that should render "Buy on Amazon" / "Open basket" actions.
  - Keep existing templates valid; unknown/optional fields must not break older app versions unless a deliberate version bump is chosen.
  - Update OpenSpec specs and tests for template/sharing formats if fields enter shared envelopes.
- **Data quality/safety**:
  - Product matches must record confidence and evidence (Amazon ASIN/URL, OFF product code/URL); low-confidence matches should be flagged for review, not silently published.
  - Generated content must avoid fabricated nutrition/rating data, matching current template constraints.
  - Affiliate/disclosure requirements and Amazon API/scraping terms must be reviewed before production use.
- **Non-goals (initial)**: fully automated unsupervised publishing, automatic price tracking, user-authored remote catalog UI, or modifying existing tasting ratings/persistence behavior beyond optional link fields.