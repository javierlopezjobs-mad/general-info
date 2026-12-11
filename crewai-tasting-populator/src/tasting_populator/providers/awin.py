from __future__ import annotations

import json
import urllib.parse
import urllib.request
from collections.abc import Callable, Sequence
from typing import Any

from tasting_populator.config import AwinConfig
from tasting_populator.models import CandidateProduct, CommerceLink

HttpGetter = Callable[[str, dict[str, str]], bytes]

MAX_FEED_BYTES = 25 * 1024 * 1024
AWIN_DEEP_LINK = "https://www.awin1.com/cread.php"


def _default_http_get(url: str, headers: dict[str, str]) -> bytes:
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=20) as response:  # noqa: S310 - https enforced below
        if not url.lower().startswith("https://"):
            raise ValueError("Awin requests must use https")
        data = response.read(MAX_FEED_BYTES + 1)
    if len(data) > MAX_FEED_BYTES:
        raise ValueError("Awin response exceeded the size limit")
    return data


def build_deep_link(publisher_id: str, advertiser_id: str, merchant_url: str) -> str:
    query = urllib.parse.urlencode(
        {
            "awinmid": advertiser_id,
            "awinaffid": publisher_id,
            "ued": merchant_url,
        }
    )
    return f"{AWIN_DEEP_LINK}?{query}"


class AwinProvider:
    """Awin adapter.

    Awin is an affiliate network: product discovery comes from a configured
    product feed and outbound links are wrapped in an Awin deep link. Awin does
    not expose one universal multi-item cart, so ``build_basket_link`` returns
    ``None`` and the caller falls back to individual product links.
    """

    id = "awin"

    def __init__(self, config: AwinConfig, http_get: HttpGetter | None = None) -> None:
        self._config = config
        self._http_get = http_get or _default_http_get

    def search(self, query: str, market: str, limit: int = 10) -> list[CandidateProduct]:
        if not self._config.feed_url:
            raise ValueError(
                "AWIN_PRODUCT_FEED_URL is required to search Awin products"
            )
        headers = {
            "Authorization": f"Bearer {self._config.access_token}",
            "x-api-key": self._config.access_token,
            "Accept": "application/json",
        }
        raw = self._http_get(self._config.feed_url, headers)
        products = self._parse_feed(json.loads(raw), market)
        tokens = [token for token in query.lower().split() if token]
        matches = [
            product
            for product in products
            if all(token in self._haystack(product) for token in tokens)
        ]
        return matches[:limit]

    def build_product_link(self, product: CandidateProduct) -> CommerceLink | None:
        if product.url is None:
            return None
        advertiser_id = product.merchantId or self._config.advertiser_id
        if not advertiser_id:
            return None
        return CommerceLink(
            provider=self.id,
            url=build_deep_link(
                self._config.publisher_id,
                advertiser_id,
                str(product.url),
            ),
        )

    def build_basket_link(self, products: Sequence[CandidateProduct]) -> CommerceLink | None:
        return None

    @staticmethod
    def _haystack(product: CandidateProduct) -> str:
        parts = [product.name, product.brand or "", product.merchant or ""]
        return " ".join(parts).lower()

    @staticmethod
    def _parse_feed(payload: Any, market: str) -> list[CandidateProduct]:
        entries = payload.get("products") if isinstance(payload, dict) else payload
        if not isinstance(entries, list):
            raise ValueError("Awin product feed did not contain a product list")
        products: list[CandidateProduct] = []
        for entry in entries:
            if not isinstance(entry, dict):
                continue
            entry_market = str(entry.get("market") or entry.get("country") or market)
            if entry_market and entry_market.lower() != market.lower():
                continue
            name = entry.get("name") or entry.get("product_name") or entry.get("title")
            if not isinstance(name, str) or not name.strip():
                continue
            url = entry.get("url") or entry.get("merchant_url") or entry.get("product_url")
            if not isinstance(url, str) or not url.lower().startswith(("http://", "https://")):
                url = None
            barcode = entry.get("barcode") or entry.get("ean") or entry.get("gtin")
            advertiser_id = _first_value(
                entry,
                "advertiser_id",
                "advertiserId",
                "programme_id",
                "programId",
                "merchant_id",
                "merchantId",
                "awinmid",
            )
            products.append(
                CandidateProduct(
                    provider="awin",
                    providerProductId=str(entry.get("id") or entry.get("product_id") or "") or None,
                    name=name.strip(),
                    brand=(str(entry["brand"]).strip() if entry.get("brand") else None),
                    url=url,
                    barcode=(str(barcode).strip() if barcode else None),
                    merchant=(str(entry["merchant"]).strip() if entry.get("merchant") else None),
                    merchantId=(str(advertiser_id).strip() if advertiser_id else None),
                )
            )
        return products


def _first_value(entry: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        value = entry.get(key)
        if value not in (None, ""):
            return value
    return None
