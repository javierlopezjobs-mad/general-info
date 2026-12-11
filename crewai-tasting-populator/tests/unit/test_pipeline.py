from __future__ import annotations

from collections.abc import Sequence

from tasting_populator.models import CandidateProduct, CommerceLink, SourcedNote
from tasting_populator.pipeline import ThemeRequest, generate_draft, to_template_definition
from tasting_populator.research import OffProduct


class FakeProvider:
    id = "fake"

    def __init__(self, barcode: str | None = "1234567890123") -> None:
        self._barcode = barcode

    def search(self, query: str, market: str, limit: int = 10) -> list[CandidateProduct]:
        return [
            CandidateProduct(
                provider="fake",
                providerProductId="p1",
                name="Olive Oil",
                brand="Brand",
                url="https://merchant.example/olive-oil",
                barcode=self._barcode,
            )
        ]

    def build_product_link(self, product: CandidateProduct) -> CommerceLink | None:
        return CommerceLink(provider="fake", url="https://merchant.example/olive-oil?aff=1")

    def build_basket_link(self, products: Sequence[CandidateProduct]) -> CommerceLink | None:
        return None


class FakeOffClient:
    def __init__(self, product: OffProduct | None) -> None:
        self._product = product

    def lookup_barcode(self, barcode: str) -> OffProduct | None:
        return self._product

    def search(self, name: str, brand: str | None = None) -> list[OffProduct]:
        return [self._product] if self._product else []


MATCH = OffProduct(
    code="1234567890123",
    name="Olive Oil",
    brands="Brand",
    url="https://world.openfoodfacts.org/product/1234567890123",
)


def _collector(product_name: str, urls: Sequence[str]) -> list[SourcedNote]:
    return [
        SourcedNote(
            text=f"{product_name} is grassy and peppery.",
            sourceUrl=urls[0],
        )
    ]


def _request() -> ThemeRequest:
    return ThemeRequest(
        theme_id="olive-oil",
        query="olive oil",
        names={"en": "Olive oil", "es": "Aceite de oliva"},
        descriptions={"en": "Compare styles."},
        market="es",
        source_urls={"en": {"Olive Oil": ["https://example.com/review"]}},
    )


def test_generate_draft_builds_locales_links_and_notes():
    draft = generate_draft(
        _request(),
        FakeProvider(),
        FakeOffClient(MATCH),
        note_collector=_collector,
    )
    assert set(draft.locales) == {"en", "es"}
    en = draft.locales["en"].payload
    assert en.products[0].link is not None
    assert en.products[0].note == "Olive Oil is grassy and peppery."
    assert draft.locales["es"].payload.products[0].note is None
    assert str(draft.sources["en"]["Olive Oil"][0].sourceUrl) == "https://example.com/review"
    assert draft.reviewRequired is False

    definition = to_template_definition(draft)
    assert definition.locales["en"].version == 2
    assert definition.locales["en"].kind == "tasting-share"


def test_low_confidence_flags_review():
    draft = generate_draft(
        _request(),
        FakeProvider(barcode=None),
        FakeOffClient(None),
        note_collector=_collector,
    )
    assert draft.reviewRequired is True
    assert draft.evidence[0].reviewRequired is True


class MarketProvider(FakeProvider):
    def __init__(self) -> None:
        super().__init__(barcode=None)
        self.searched: list[str] = []

    def search(self, query: str, market: str, limit: int = 10) -> list[CandidateProduct]:
        self.searched.append(market)
        return [
            CandidateProduct(
                provider="fake",
                providerProductId=market,
                name=f"Olive {market}",
                brand="Brand",
                url=f"https://merchant.example/{market}",
            )
        ]


def test_generate_draft_searches_multiple_markets():
    request = ThemeRequest(
        theme_id="olive-oil",
        query="olive oil",
        names={"en": "Olive oil", "es": "Aceite de oliva"},
        market="es",
        markets=["es", "fr"],
    )
    provider = MarketProvider()
    draft = generate_draft(
        request, provider, FakeOffClient(None), note_collector=_collector
    )
    assert provider.searched == ["es", "fr"]
    names = [product.name for product in draft.locales["en"].payload.products]
    assert names == ["Olive es", "Olive fr"]


def test_generate_draft_dedupes_across_markets():
    class DuplicateProvider(FakeProvider):
        def search(
            self, query: str, market: str, limit: int = 10
        ) -> list[CandidateProduct]:
            return [
                CandidateProduct(
                    provider="fake",
                    providerProductId=market,
                    name=f"Olive {market}",
                    brand="Brand",
                    url=f"https://merchant.example/{market}",
                    barcode="1234567890123",
                )
            ]

    request = ThemeRequest(
        theme_id="olive-oil",
        query="olive oil",
        names={"en": "Olive oil"},
        markets=["es", "fr"],
    )
    draft = generate_draft(
        request, DuplicateProvider(), FakeOffClient(None), note_collector=_collector
    )
    names = [product.name for product in draft.locales["en"].payload.products]
    assert names == ["Olive es"]
