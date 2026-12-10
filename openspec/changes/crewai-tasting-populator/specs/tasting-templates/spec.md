## MODIFIED Requirements

### Requirement: Template products are lightweight placeholders
Starter products provided by a template SHALL contain only identifying and quantity information consistent with the share payload (name and, where provided, brand, quantity, barcode, note, or a provider-agnostic commerce link). The system MUST NOT fabricate nutrition data or ratings for template products.

#### Scenario: Starter product is added without fabricated data
- **WHEN** a tasting is created from a template that includes a starter product
- **THEN** the created product contains only the template-provided share-compatible identifying, quantity, and optional commerce-link fields and no nutrition or rating data

#### Scenario: Starter product is unrated
- **WHEN** a tasting is created from a template that includes a starter product
- **THEN** the starter product is not rated

#### Scenario: Starter product keeps its commerce link
- **WHEN** a template's starter product includes a commerce link with a provider identifier and URL
- **THEN** the created product keeps that provider identifier and URL

#### Scenario: Starter product without a commerce link remains valid
- **WHEN** a template's starter product has no commerce link
- **THEN** the tasting is created successfully without a link for that product

## ADDED Requirements

### Requirement: Templates may carry provider-agnostic commerce links
A tasting template SHALL be able to carry an optional commerce link per starter product and an optional tasting-level basket/cart link. Each link SHALL be represented by a provider identifier and a URL, and the schema MUST NOT name a specific marketplace.

#### Scenario: Template product includes a provider link
- **WHEN** a template defines a commerce link for a starter product
- **THEN** the template content carries the link's provider identifier and URL

#### Scenario: Template defines a tasting-level basket link
- **WHEN** a template defines a basket/cart link for the tasting
- **THEN** the template content carries the basket link's provider identifier and URL

#### Scenario: Template without commerce links remains valid
- **WHEN** a template defines no commerce links
- **THEN** the template remains valid and can be applied

#### Scenario: Invalid commerce link is dropped
- **WHEN** a template link is not a record with a provider identifier and an accepted URL
- **THEN** the invalid link is dropped without invalidating the template

#### Scenario: Unknown provider is preserved and rendered generically
- **WHEN** a template link uses a provider identifier the app does not recognise
- **THEN** the link is preserved and shown with a generic label rather than being dropped

### Requirement: Templates may come from the bundled set or the remote catalog
The system SHALL offer templates from the bundled set and from the remote catalog, SHALL keep bundled templates available when the catalog is unavailable, and SHALL treat a catalog entry with the same stable identifier as an update to that template rather than as a duplicate.

#### Scenario: Bundled and catalog templates are both offered
- **WHEN** the app has a successful catalog cache and bundled templates
- **THEN** the user can choose from both sources in one template list

#### Scenario: A catalog entry updates a bundled template
- **WHEN** the catalog contains a template with the same stable identifier as a bundled template
- **THEN** the app uses the catalog version as the update rather than showing two entries

#### Scenario: The catalog is unavailable
- **WHEN** the catalog has never synced or the latest sync failed
- **THEN** the bundled templates remain available
