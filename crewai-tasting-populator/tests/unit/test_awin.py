from __future__ import annotations

import json

import pytest

from tasting_populator.config import AwinConfig
from tasting_populator.providers.awin import AwinProvider

FEED = {
    "products": [
        {
            "id": "1",
            "advertiser_id": "adv-olive",
            "name": "Extra Virgin Olive Oil",
            "brand": "Finca",
            "url": "https://merchant.example/olive-oil",
            "barcode": "1234567890123",
            "market": "es",
        },
        {
            "id": "2",
            "advertiser_id": "adv-wine",
            "name": "Red Wine",
            "brand": "Bodega",
            "url": "https://merchant.example/wine",
            "market": "es",
        },
        {
            "id": "3",
            "advertiser_id": "adv-fr",
            "name": "Olive Oil Deluxe",
            "brand": "Elsewhere",
            "url": "https://merchant.example/deluxe",
            "market": "fr",
        },
        {
            "id": "4",
            "name": "No Advertiser Oil",
            "brand": "Unlinked",
            "url": "https://merchant.example/unlinked",
            "market": "es",
        },
    ]
}


def _config(**overrides) -> AwinConfig:
    values = dict(
        publisher_id="publisher",
        access_token="token",
        advertiser_id="",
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


def test_parser_captures_advertiser_id_per_product():
    provider = AwinProvider(_config(), http_get=_feed_getter)
    results = provider.search("red", "es")
    assert results[0].merchantId == "adv-wine"


def test_link_uses_each_product_advertiser_id():
    provider = AwinProvider(_config(advertiser_id="global"), http_get=_feed_getter)
    olive = provider.search("olive oil", "es")[0]
    wine = provider.search("red wine", "es")[0]

    assert "awinmid=adv-olive" in str(provider.build_product_link(olive).url)
    assert "awinmid=adv-wine" in str(provider.build_product_link(wine).url)


def test_link_falls_back_to_configured_advertiser_id():
    provider = AwinProvider(_config(advertiser_id="fallback"), http_get=_feed_getter)
    product = provider.search("no advertiser", "es")[0]
    assert "awinmid=fallback" in str(provider.build_product_link(product).url)


def test_link_is_none_without_any_advertiser_id():
    provider = AwinProvider(_config(), http_get=_feed_getter)
    product = provider.search("no advertiser", "es")[0]
    assert provider.build_product_link(product) is None


def test_build_product_link_wraps_merchant_url():
    provider = AwinProvider(_config(), http_get=_feed_getter)
    product = provider.search("olive oil", "es")[0]
    link = provider.build_product_link(product)
    assert link is not None
    assert link.provider == "awin"
    assert "awinaffid=publisher" in str(link.url)
    assert "merchant.example" in str(link.url)


def test_basket_is_optional():
    provider = AwinProvider(_config(), http_get=_feed_getter)
    products = provider.search("olive oil", "es")
    assert provider.build_basket_link(products) is None


def test_search_requires_feed_url():
    provider = AwinProvider(_config(feed_url=""), http_get=_feed_getter)
    with pytest.raises(ValueError, match="AWIN_PRODUCT_FEED_URL"):
        provider.search("olive", "es")


def test_config_requires_publisher_and_token_only(monkeypatch):
    for name in ("AWIN_PUBLISHER_ID", "AWIN_ACCESS_TOKEN", "AWIN_ADVERTISER_ID"):
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(ValueError, match="AWIN_PUBLISHER_ID"):
        AwinConfig.from_env()

    monkeypatch.setenv("AWIN_PUBLISHER_ID", "publisher")
    monkeypatch.setenv("AWIN_ACCESS_TOKEN", "token")
    config = AwinConfig.from_env()
    assert config.advertiser_id == ""
