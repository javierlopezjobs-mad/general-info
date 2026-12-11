## MODIFIED Requirements

### Requirement: The payload carries only a compact subset of the tasting
The system SHALL build the payload from the tasting's name and date and, per product, only its name and its optional brand, quantity, barcode, note, and provider-agnostic commerce link. It SHALL also carry the tasting-level optional basket/cart link. It SHALL drop the full stored product record and every field not named here.

#### Scenario: Heavy fields are omitted
- **WHEN** a product carries nutrition data or other stored detail
- **THEN** the payload contains only the product's name, brand, quantity, barcode, note, and optional commerce link

#### Scenario: Optional product fields may be absent
- **WHEN** a product has no brand, quantity, barcode, note, or commerce link
- **THEN** the payload omits those fields rather than emitting empty values

#### Scenario: Commerce links travel with a shared tasting
- **WHEN** a shared tasting has a product commerce link or a tasting-level basket link
- **THEN** the payload carries each link's provider identifier and URL

#### Scenario: Missing commerce links are omitted
- **WHEN** a shared tasting has no product commerce links and no basket link
- **THEN** the payload carries no commerce-link fields

## ADDED Requirements

### Requirement: Commerce links are validated and sanitised
The system SHALL accept a received commerce link only when it is a record with a non-empty provider identifier and an `http` or `https` URL within the configured length cap; otherwise it SHALL drop the link and keep the rest of the tasting valid. The system MUST NOT automatically fetch a received commerce URL.

#### Scenario: Unsafe URL scheme is dropped
- **WHEN** a received commerce link uses a scheme other than `http` or `https`
- **THEN** the system drops the link and keeps the tasting otherwise valid

#### Scenario: Malformed link is dropped
- **WHEN** a received commerce link is missing a provider identifier or a URL
- **THEN** the system drops the link and keeps the tasting otherwise valid

#### Scenario: Oversized link is dropped
- **WHEN** a received commerce URL exceeds the configured length cap
- **THEN** the system drops the link and keeps the tasting otherwise valid

#### Scenario: Unknown provider is preserved
- **WHEN** a received commerce link uses a provider identifier the app does not recognise
- **THEN** the system preserves the link and renders it with a generic label

#### Scenario: A received link is not auto-fetched
- **WHEN** a shared tasting containing commerce links is previewed or imported
- **THEN** the app does not perform a network request to the linked URL

### Requirement: Commerce links are additive and backward compatible
Commerce links SHALL be optional additive fields and MUST NOT require a change to the share envelope version. A reader that does not know the fields SHALL drop them without rejecting the payload.

#### Scenario: Envelope version is unchanged
- **WHEN** a payload carries commerce links
- **THEN** its `version` remains the current share format version

#### Scenario: Older reader ignores links
- **WHEN** a payload carrying commerce links is read by a version that does not know the fields
- **THEN** the tasting is still accepted and the unknown link fields are dropped

#### Scenario: Newer reader preserves links
- **WHEN** a payload carrying valid commerce links is read by a version that supports them
- **THEN** the valid links are preserved on the resulting tasting
