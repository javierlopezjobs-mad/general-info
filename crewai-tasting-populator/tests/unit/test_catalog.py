from __future__ import annotations

import json
import re

import pytest

from tasting_populator.catalog import build_catalog
from tasting_populator.validation import ValidationError


def _json_ld(page: str) -> dict:
    match = re.search(
        r'<script type="application/ld\+json">(.*?)</script>', page, re.DOTALL
    )
    assert match is not None
    return json.loads(match.group(1))


def test_build_catalog_creates_every_surface(draft, tmp_path):
    build_catalog([draft], "https://tastings.example.com", tmp_path)

    assert (tmp_path / "tastings" / "olive-oil.json").exists()
    assert (tmp_path / "en" / "tastings" / "olive-oil.html").exists()
    assert (tmp_path / "es" / "tastings" / "olive-oil.html").exists()
    assert (tmp_path / "index.html").exists()
    assert (tmp_path / "manifest.json").exists()
    assert (tmp_path / "sitemap.xml").exists()
    assert (tmp_path / "robots.txt").exists()
    assert (tmp_path / "llms.txt").exists()

    manifest = json.loads((tmp_path / "manifest.json").read_text())
    entry = manifest["tastings"][0]
    assert manifest["version"] == 1
    assert entry["templateId"] == "olive-oil"
    assert entry["locales"] == ["en", "es"]
    assert entry["htmlUrls"]["es"].endswith("/es/tastings/olive-oil.html")
    assert entry["jsonUrl"].endswith("/tastings/olive-oil.json")
    assert entry["hash"].startswith("sha256:")
    assert entry["approved"] is True

    page = (tmp_path / "en" / "tastings" / "olive-oil.html").read_text()
    assert "Olive Oil" in page
    assert '<link rel="canonical" href="https://tastings.example.com/en/tastings/olive-oil.html">' in page
    assert 'hreflang="es"' in page
    assert 'hreflang="x-default"' in page
    assert "rel=\"sponsored nofollow noopener\"" in page
    assert "aggregateRating" not in page

    structured = _json_ld(page)
    product_names = [
        item["item"]["name"]
        for item in structured["@graph"][1]["itemListElement"]
    ]
    assert product_names == ["Olive Oil"]
    assert structured["@graph"][1]["itemListElement"][0]["item"]["offers"]["url"].startswith(
        "https://www.awin1.com"
    )


def test_staging_marks_review_drafts_noindex(draft, tmp_path):
    reviewed = draft.model_copy(update={"reviewRequired": True})
    with pytest.raises(ValidationError, match="review"):
        build_catalog([reviewed], "https://tastings.example.com", tmp_path)
    build_catalog([reviewed], "https://tastings.example.com", tmp_path, staging=True)
    page = (tmp_path / "en" / "tastings" / "olive-oil.html").read_text()
    assert '<meta name="robots" content="noindex, nofollow">' in page


def test_manifest_is_the_only_source_for_llms(draft, tmp_path):
    build_catalog([draft], "https://tastings.example.com", tmp_path)
    llms = (tmp_path / "llms.txt").read_text()
    assert "Olive oil tasting (en)" in llms
    assert "manifest.json" in llms
