## ADDED Requirements

### Requirement: The catalog publishes a page and raw JSON for every tasting
The Cloudflare Pages catalog SHALL publish, for every approved tasting, a human-readable HTML page and the raw tasting JSON used by the app, and the two SHALL be generated from the same validated template definition.

#### Scenario: An approved tasting is published
- **WHEN** an approved tasting is deployed to the catalog
- **THEN** the catalog contains both an HTML page and a raw tasting JSON file for it

#### Scenario: HTML and JSON are generated from one source
- **WHEN** a tasting's validated JSON changes and the catalog is rebuilt
- **THEN** both its HTML page and its raw JSON reflect the same change

#### Scenario: An invalid tasting is not published
- **WHEN** a tasting fails validation before publication
- **THEN** no page or JSON file is published for it and any existing published version is left unchanged

### Requirement: The catalog provides a machine-readable manifest
The catalog SHALL publish a manifest that lists each available tasting with its stable `templateId`, `updatedAt` freshness marker, locales, HTML URL, JSON URL, and an optional content hash, so clients can discover and fetch only what changed.

#### Scenario: The manifest lists available tastings
- **WHEN** the catalog is deployed
- **THEN** its manifest lists every available tasting with the fields needed to locate and compare it

#### Scenario: Unknown manifest fields are tolerated
- **WHEN** a reader encounters manifest fields it does not understand
- **THEN** it ignores those fields and continues to read the manifest

### Requirement: Catalog pages are optimised for search engines
Each tasting page SHALL include a descriptive title and meta description, a canonical URL, per-locale `hreflang` alternates, an `updatedAt` freshness marker, and Open Graph/Twitter metadata, and the catalog SHALL publish a `sitemap.xml` and `robots.txt`.

#### Scenario: A page has canonical and locale metadata
- **WHEN** a tasting page is rendered for a locale
- **THEN** it declares a canonical URL and alternate links for the other available locales

#### Scenario: Pages are discoverable through the sitemap
- **WHEN** a crawler requests `sitemap.xml`
- **THEN** the sitemap lists the published tasting pages

#### Scenario: Crawlers are given rules
- **WHEN** a crawler requests `robots.txt`
- **THEN** the catalog returns crawl rules and points at the sitemap

### Requirement: Catalog pages support LLM discovery
Each tasting page SHALL use semantic headings and a clear product list, SHALL show sources and commerce links, SHALL link to its raw JSON, and the catalog SHALL publish an `llms.txt` entry point. Pages SHALL embed schema.org structured data derived from the validated JSON.

#### Scenario: A page exposes structured, readable content
- **WHEN** an LLM or agent reads a tasting page
- **THEN** it can identify the tasting, its products, its notes, its sources, and the links to buy the products

#### Scenario: A page links to its raw data
- **WHEN** a reviewer opens a tasting page
- **THEN** the page links to the exact raw JSON used by the app

#### Scenario: The catalog offers an LLM entry point
- **WHEN** an agent requests `llms.txt`
- **THEN** the catalog describes itself and points to the catalog and tasting content

### Requirement: Page content and structured data never fabricate claims
The HTML copy and schema.org structured data SHALL be derived only from the validated tasting JSON and MUST NOT introduce ratings, nutrition, or other claims that are absent from that JSON.

#### Scenario: A tasting with no ratings is rendered
- **WHEN** a published tasting contains no product ratings
- **THEN** neither the page nor its structured data presents a rating

#### Scenario: Rendered fields match the JSON
- **WHEN** a page is generated
- **THEN** the product facts, notes, sources, and commerce links shown on the page match the validated JSON

### Requirement: Catalog pages are localised with stable URLs
Each available locale SHALL have its own page and raw JSON path, with stable slugs and canonical URLs, so a tasting can be linked to and reviewed in either English or Spanish.

#### Scenario: Each locale has its own page
- **WHEN** a tasting is available in English and Spanish
- **THEN** the catalog publishes a page for each locale with stable URLs

#### Scenario: The rendered locale matches the URL
- **WHEN** a user opens a localized tasting page
- **THEN** the page content is shown in the locale identified by that URL

### Requirement: The app syncs the catalog in the background on launch
On app launch the system SHALL make a background HTTPS request for the catalog manifest and SHALL NOT block app startup or the user's current screen on the result.

#### Scenario: Sync starts in the background
- **WHEN** the app launches
- **THEN** it requests the catalog manifest in the background without blocking startup

#### Scenario: Sync does not interrupt the user
- **WHEN** the background sync is running or fails
- **THEN** the user can continue using the app

### Requirement: The app downloads only new or changed tastings
The system SHALL compare each manifest entry against what it already has and SHALL download only entries that are new or whose freshness marker or hash has changed.

#### Scenario: Only changed tastings are downloaded
- **WHEN** the manifest lists tastings the app already has at the same freshness marker or hash
- **THEN** the app does not download them again

#### Scenario: A new tasting is downloaded
- **WHEN** the manifest lists a tasting the app does not have
- **THEN** the app downloads its raw JSON

#### Scenario: An updated tasting is downloaded
- **WHEN** the manifest lists a tasting whose freshness marker or hash differs from the cached copy
- **THEN** the app downloads the updated raw JSON

### Requirement: The app validates catalog input before use
The system SHALL treat the manifest and downloaded files as untrusted, SHALL apply response-size and file-count limits, SHALL validate each tasting through the existing template/share sanitisation path, and SHALL skip or reject unsupported manifest or envelope versions without affecting cached or bundled templates.

#### Scenario: An invalid tasting is rejected
- **WHEN** a downloaded tasting fails validation
- **THEN** the app does not cache or use it and keeps the previous cached copy if one exists

#### Scenario: An unsupported version is skipped
- **WHEN** a downloaded tasting declares a version newer than the app supports
- **THEN** the app skips it and leaves cached and bundled templates unchanged

#### Scenario: Oversized responses are refused
- **WHEN** the manifest or a tasting file exceeds the configured size limit
- **THEN** the app refuses it rather than consuming unbounded data

### Requirement: The app caches catalog tastings and works offline
The system SHALL persist successfully downloaded catalog tastings locally, SHALL keep them available across restarts, and SHALL fall back to the bundled templates plus the last successful cache when the catalog is unreachable or invalid.

#### Scenario: Cached tastings survive a restart
- **WHEN** the app has successfully synced catalog tastings and is restarted
- **THEN** the cached catalog tastings are still available

#### Scenario: Offline launch still has templates
- **WHEN** the app launches without network access
- **THEN** the bundled templates and the last successful catalog cache remain available

#### Scenario: A failed sync changes nothing
- **WHEN** the catalog request fails or returns invalid data
- **THEN** the app's cached and bundled templates are left unchanged

### Requirement: Catalog lifecycle is add-and-update in the first version
The first version SHALL add and update catalog tastings and SHALL NOT delete a cached tasting solely because it is absent from the manifest.

#### Scenario: An absent entry is retained
- **WHEN** a previously cached tasting is missing from the current manifest
- **THEN** the app keeps the cached copy rather than deleting it

### Requirement: The app never consumes the catalog HTML
The system SHALL use only the manifest and the raw tasting JSON, and SHALL NOT load, parse, or render the catalog HTML pages inside the app.

#### Scenario: Sync ignores HTML
- **WHEN** the app synchronizes with the catalog
- **THEN** it fetches the manifest and tasting JSON only, not the HTML pages
