from __future__ import annotations

import json

import pytest

from tasting_populator.config import AwinConfig
from tasting_populator.providers.awin import AwinProvider

FEED = {
    "products": [
        {
            "id": "1",
            "name": "Extra Virgin Olive Oil",
            "brand": "Finca",
            "url": "https://merchant.example/olive-oil",
            "barcode": "1234567890123",
            "market": "es",
        },
        {
            "id": "2",
            "name": "Red Wine",
            "brand": "Bodega",
            "url": "https://merchant.example/wine",
            "market": "es",
        },
        {
            "id": "3",
            "name": "Olive Oil Deluxe",
            "brand": "Elsewhere",
            "url": "https://merchant.example/deluxe",
            "market": "fr",
        },
    ]
}


def _config(**overrides) -> AwinConfig:
    values = dict(
        publisher_id="publisher",
        access_token="token",
        advertiser_id="advertiser",
        market="es",
        feed_url="https://feed.example/products.json",
    )
    values.update(overrides)
    return AwinConfig(**values)


def _feed_getter(url, headers):
    return json.dumps(FEED).encode()


def test_search_filters_by_query_and_market():
    provider = AwinProvider(_config(), http_get=_feed_getter)
    results = provider.search("olive oil", "es")
    assert [item.name for item in results] == ["Extra Virgin Olive Oil"]
    assert results[0].barcode == "1234567890123"


def test_build_product_link_wraps_merchant_url():
    provider = AwinProvider(_config(), http_get=_feed_getter)
    product = provider.search("olive", "es")[0]
    link = provider.build_product_link(product)
    assert link is not None
    assert link.provider == "awin"
    assert "awinmid=advertiser" in str(link.url)
    assert "awinaffid=publisher" in str(link.url)
    assert "merchant.example" in str(link.url)


def test_basket_is_optional():
    provider = AwinProvider(_config(), http_get=_feed_getter)
    products = provider.search("olive", "es")
    assert provider.build_basket_link(products) is None


def test_search_requires_feed_url():
    provider = AwinProvider(_config(feed_url=""), http_get=_feed_getter)
    with pytest.raises(ValueError, match="AWIN_PRODUCT_FEED_URL"):
        provider.search("olive", "es")


def test_config_requires_credentials(monkeypatch):
    for name in ("AWIN_PUBLISHER_ID", "AWIN_ACCESS_TOKEN", "AWIN_ADVERTISER_ID"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ValueError, match="AWIN_PUBLISHER_ID"):
        AwinConfig.from_env()
