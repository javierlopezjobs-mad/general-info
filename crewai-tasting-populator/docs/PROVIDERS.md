# Adding a product provider

A provider is a small adapter behind `ProductProvider`
(`src/tasting_populator/providers/base.py`):

```python
class ProductProvider(Protocol):
    id: str
    def search(self, query: str, market: str, limit: int = 10) -> list[CandidateProduct]: ...
    def build_product_link(self, product: CandidateProduct) -> CommerceLink | None: ...
    def build_basket_link(self, products: Sequence[CandidateProduct]) -> CommerceLink | None: ...
```

## Steps

1. Add `providers/<name>.py` implementing the three methods.
2. Register it in `providers/registry.py` with a factory.
3. Add configuration for credentials/market in `config.py`.
4. Add fixture-based tests under `tests/unit/` (no live network calls).
5. Optionally expose it as a CrewAI agent via `providers/agents.py`.

## Rules

- Never add provider-specific fields to the tasting schema. Links stay
  `{ provider, url }`.
- Return `None` from `build_basket_link` when the provider has no multi-item
  cart; the app falls back to individual product links.
- Only emit `http`/`https` URLs and keep them within the link length cap.
- Record provider product ids as evidence so matches can be reviewed.
- Keep merchant/advertiser/program ids per product in `CandidateProduct.merchantId`;
  a single global advertiser id does not work for multi-merchant feeds. A global
  config value is only a fallback for feeds that omit the id.
- `search` is called once per market. Providers that have no per-market feeds can
  filter one feed by its entries; providers with separate feeds should map
  `market -> feed URL` in configuration (Awin uses `AWIN_PRODUCT_FEEDS`).

The first provider is Awin. Amazon can be added later as its own adapter without
touching the catalog, the template schema, or the app contract.
