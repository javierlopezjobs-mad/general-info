## ADDED Requirements

### Requirement: Products are sourced through a pluggable provider layer
The pipeline SHALL select candidate products through a product-provider interface rather than through code specific to any marketplace, so that each provider can be added or removed without changing the tasting schema or downstream pipeline.

#### Scenario: A tasting theme is processed with the configured provider
- **WHEN** the pipeline runs for a theme and a provider is configured
- **THEN** it selects candidate products through that provider's adapter

#### Scenario: No provider is usable
- **WHEN** no provider is configured or the configured provider cannot be used
- **THEN** the pipeline reports a readable error and produces no publishable draft

### Requirement: Awin is the first product provider
The first implementation SHALL provide an Awin provider adapter and configuration for the required affiliate/publisher credentials and target market.

#### Scenario: Default first-version configuration selects Awin
- **WHEN** the first version runs without an alternative provider override
- **THEN** it selects products through the Awin adapter

#### Scenario: Awin credentials are missing
- **WHEN** the Awin provider is selected but its credentials are not configured
- **THEN** the pipeline fails with a readable error instead of producing links

### Requirement: Providers are extensible without schema changes
Adding a new provider SHALL require only a new adapter registered behind the provider interface and SHALL NOT require changes to the generated tasting JSON format or to existing adapters.

#### Scenario: A new provider is registered
- **WHEN** a new provider adapter is registered and selected
- **THEN** the pipeline can source products from it and emit the same tasting JSON shape

#### Scenario: Provider capabilities differ
- **WHEN** a selected provider cannot build a basket/cart link
- **THEN** it omits the basket link and the draft remains valid

### Requirement: Products are verified against Open Food Facts
The pipeline SHALL attempt to match each selected product to Open Food Facts and SHALL record the resulting evidence for the match.

#### Scenario: A product matches Open Food Facts
- **WHEN** a selected product matches an Open Food Facts entry
- **THEN** the draft records the Open Food Facts product code and URL as evidence

#### Scenario: A product does not match Open Food Facts
- **WHEN** a selected product cannot be matched
- **THEN** the draft records the absence of a match rather than inventing one

### Requirement: Tasting notes are collected with source capture
The pipeline SHALL collect product facts and tasting notes from web sources and SHALL record the source of each collected note or description.

#### Scenario: Notes are collected from web sources
- **WHEN** the pipeline collects tasting notes for a product
- **THEN** it records the source reference used for those notes

#### Scenario: A fact cannot be sourced
- **WHEN** a fact or note has no verifiable source
- **THEN** the pipeline does not fabricate it for the draft

### Requirement: Generated output conforms to the Tasting Partner template envelope
The pipeline SHALL emit a template definition containing `templateId`, `updatedAt`, and a `locales` map whose values are `tasting-share` envelopes with `version`, `kind: "tasting-share"`, and `payload`.

#### Scenario: A draft is exported
- **WHEN** the pipeline exports a generated draft
- **THEN** the file is a template definition with stable identity, a freshness marker, and per-locale `tasting-share` envelopes

#### Scenario: A locale is generated
- **WHEN** a locale is included in the draft
- **THEN** its content is carried inside a `tasting-share` envelope with the expected `version` and `kind`

### Requirement: Commerce links are provider-agnostic
Each generated product link and any tasting-level basket/cart link SHALL be represented as a provider identifier plus a URL, without naming a specific marketplace in the field schema.

#### Scenario: A product link is attached
- **WHEN** the pipeline attaches a link to a product
- **THEN** the link contains a `provider` identifier and a `url`

#### Scenario: A basket link is available
- **WHEN** the selected provider can build a basket/cart link for the chosen products
- **THEN** the tasting payload carries a basket link with the same provider-and-url shape

#### Scenario: The provider changes
- **WHEN** the same pipeline runs with a different provider
- **THEN** the generated links carry the new provider identifier without changing the JSON field schema

### Requirement: Low-confidence matches are flagged, not silently published
The pipeline SHALL record a confidence level and evidence for each product match and SHALL flag low-confidence matches for human review instead of publishing them automatically.

#### Scenario: A low-confidence match is found
- **WHEN** a product match falls below the configured confidence threshold
- **THEN** the draft flags the product for review and does not auto-publish it

#### Scenario: A reviewed match is published
- **WHEN** a flagged match is reviewed and accepted
- **THEN** the draft can be published with the recorded evidence

### Requirement: Drafts are validated before export
A generated draft SHALL be validated against the expected template envelope and link rules before it can be exported or published.

#### Scenario: An invalid draft is rejected
- **WHEN** a generated draft does not conform to the expected envelope
- **THEN** validation fails with a readable error and no file is exported

#### Scenario: An unsafe link is rejected
- **WHEN** a generated link does not use an accepted URL scheme or shape
- **THEN** validation drops or rejects it rather than exporting it

### Requirement: Publication is optional and reviewable
The pipeline SHALL be able to publish a validated draft to the configured Cloudflare Pages catalog and SHALL NOT publish without a validated, review-approved draft.

#### Scenario: A validated draft is published
- **WHEN** a validated and approved draft is published
- **THEN** the catalog receives the tasting JSON and a corresponding manifest entry

#### Scenario: The catalog surface is regenerated
- **WHEN** a tasting is published to the catalog
- **THEN** its HTML page, the catalog index, and the discovery artifacts are regenerated from the same validated JSON

#### Scenario: Publication fails
- **WHEN** publication fails
- **THEN** the pipeline reports the failure and leaves any existing published tasting file and page unchanged

### Requirement: Affiliate terms and disclosure are reviewed before production
Before production use the project SHALL document the selected provider's terms and the required affiliate disclosure.

#### Scenario: A provider is enabled for production
- **WHEN** a provider is enabled for production use
- **THEN** its terms and the required affiliate disclosure are documented
