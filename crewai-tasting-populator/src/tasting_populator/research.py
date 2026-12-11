from __future__ import annotations

import json
import re
import urllib.parse
import urllib.request
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from html.parser import HTMLParser

from tasting_populator.models import (
    CandidateProduct,
    ProductEvidence,
    SourcedNote,
)

HttpGetter = Callable[[str, dict[str, str]], bytes]

MAX_PAGE_BYTES = 2 * 1024 * 1024
OFF_BASE = "https://world.openfoodfacts.org"


def _default_http_get(url: str, headers: dict[str, str]) -> bytes:
    if not url.lower().startswith("https://"):
        raise ValueError("only https requests are allowed")
    request = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(request, timeout=20) as response:  # noqa: S310
        data = response.read(MAX_PAGE_BYTES + 1)
    if len(data) > MAX_PAGE_BYTES:
        raise ValueError("web response exceeded the size limit")
    return data


def _normalise(value: str) -> str:
    return re.sub(r"\s+", " ", value.strip().lower())


def _tokens(value: str) -> set[str]:
    return {token for token in re.findall(r"[a-z0-9áéíóúüñ]+", _normalise(value)) if len(token) > 2}


@dataclass(frozen=True)
class OffProduct:
    code: str
    name: str
    brands: str
    url: str


class OffClient:
    """Minimal Open Food Facts client used to verify generated products."""

    def __init__(self, http_get: HttpGetter | None = None, base: str = OFF_BASE) -> None:
        self._http_get = http_get or _default_http_get
        self._base = base.rstrip("/")

    def lookup_barcode(self, barcode: str) -> OffProduct | None:
        url = f"{self._base}/api/v2/product/{urllib.parse.quote(barcode)}.json"
        payload = json.loads(self._http_get(url, {"Accept": "application/json"}))
        if payload.get("status") != 1:
            return None
        return self._to_product(payload.get("product", {}), barcode)

    def search(self, name: str, brand: str | None = None) -> list[OffProduct]:
        terms = " ".join(part for part in (name, brand or "") if part).strip()
        query = urllib.parse.urlencode({"search_terms": terms, "json": 1, "page_size": 5})
        url = f"{self._base}/cgi/search.pl?{query}"
        payload = json.loads(self._http_get(url, {"Accept": "application/json"}))
        products = payload.get("products") or []
        results: list[OffProduct] = []
        for entry in products:
            if not isinstance(entry, dict):
                continue
            product = self._to_product(entry, str(entry.get("code") or ""))
            if product is not None:
                results.append(product)
        return results

    @staticmethod
    def _to_product(entry: dict, code: str) -> OffProduct | None:
        name = entry.get("product_name") or entry.get("product_name_en")
        if not isinstance(name, str) or not name.strip():
            return None
        product_code = str(entry.get("code") or code)
        if not product_code:
            return None
        return OffProduct(
            code=product_code,
            name=name.strip(),
            brands=str(entry.get("brands") or "").strip(),
            url=f"{OFF_BASE}/product/{urllib.parse.quote(product_code)}",
        )


def _confidence(candidate: CandidateProduct, product: OffProduct) -> float:
    if candidate.barcode and candidate.barcode == product.code:
        return 1.0
    candidate_name = _normalise(candidate.name)
    off_name = _normalise(product.name)
    if candidate_name == off_name and _normalise(candidate.brand or "") == _normalise(product.brands):
        return 0.95
    if candidate_name == off_name:
        return 0.9
    candidate_tokens = _tokens(candidate.name)
    off_tokens = _tokens(product.name)
    if not candidate_tokens or not off_tokens:
        return 0.0
    overlap = len(candidate_tokens & off_tokens) / len(candidate_tokens | off_tokens)
    return round(overlap, 2)


def verify_against_open_food_facts(
    candidate: CandidateProduct,
    client: OffClient,
    min_confidence: float = 0.75,
) -> ProductEvidence:
    match: OffProduct | None = None
    if candidate.barcode:
        match = client.lookup_barcode(candidate.barcode)
    if match is None:
        results = client.search(candidate.name, candidate.brand)
        if results:
            match = max(results, key=lambda item: _confidence(candidate, item))

    if match is None:
        return ProductEvidence(
            provider=candidate.provider,
            providerProductId=candidate.providerProductId,
            providerUrl=candidate.url,
            confidence=0.0,
            reviewRequired=True,
        )

    confidence = _confidence(candidate, match)
    return ProductEvidence(
        provider=candidate.provider,
        providerProductId=candidate.providerProductId,
        providerUrl=candidate.url,
        offCode=match.code,
        offUrl=match.url,
        confidence=confidence,
        reviewRequired=confidence < min_confidence,
    )


class _TextExtractor(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self._chunks: list[str] = []
        self._skip = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style", "noscript"}:
            self._skip += 1

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "noscript"} and self._skip:
            self._skip -= 1

    def handle_data(self, data: str) -> None:
        if not self._skip and data.strip():
            self._chunks.append(data.strip())

    def text(self) -> str:
        return re.sub(r"\s+", " ", " ".join(self._chunks)).strip()


def extract_visible_text(html: str) -> str:
    parser = _TextExtractor()
    parser.feed(html)
    return parser.text()


_SENTENCE = re.compile(r"(?<=[.!?])\s+")


def collect_notes(
    product_name: str,
    source_urls: Sequence[str],
    http_get: HttpGetter | None = None,
) -> list[SourcedNote]:
    """Collect sourced sentences about a product.

    Only sentences that mention the product's own tokens are kept, and every
    note carries the URL it came from. Nothing is generated when no source
    supports it.
    """
    getter = http_get or _default_http_get
    tokens = _tokens(product_name)
    notes: list[SourcedNote] = []
    seen: set[str] = set()
    for url in source_urls:
        if not url.lower().startswith("https://"):
            continue
        try:
            html = getter(url, {"Accept": "text/html"}).decode("utf-8", errors="replace")
        except Exception:
            continue
        for sentence in _SENTENCE.split(extract_visible_text(html)):
            sentence = sentence.strip()
            if not sentence or sentence in seen:
                continue
            if not tokens or not (tokens & _tokens(sentence)):
                continue
            if len(sentence) < 20 or len(sentence) > 400:
                continue
            seen.add(sentence)
            notes.append(SourcedNote(text=sentence, sourceUrl=url))
            break
    return notes
