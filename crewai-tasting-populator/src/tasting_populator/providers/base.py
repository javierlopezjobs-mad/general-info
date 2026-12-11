from __future__ import annotations

from typing import Protocol, Sequence, runtime_checkable

from tasting_populator.models import CandidateProduct, CommerceLink


@runtime_checkable
class ProductProvider(Protocol):
    """A source of candidate products and commerce links.

    Every provider is selected behind this interface so the tasting schema and
    the rest of the pipeline never depend on a specific marketplace.
    """

    id: str

    def search(self, query: str, market: str, limit: int = 10) -> list[CandidateProduct]:
        ...

    def build_product_link(self, product: CandidateProduct) -> CommerceLink | None:
        ...

    def build_basket_link(self, products: Sequence[CandidateProduct]) -> CommerceLink | None:
        """Return a multi-item basket link, or None when the provider has none."""
        ...
