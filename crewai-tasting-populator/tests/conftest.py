from __future__ import annotations

import pytest

from tasting_populator.models import (
    CommerceLink,
    ShareEnvelope,
    SharePayload,
    ShareProduct,
    SourcedNote,
    TastingDraft,
)

LINK = CommerceLink(
    provider="awin",
    url=(
        "https://www.awin1.com/cread.php?awinmid=1&awinaffid=2"
        "&ued=https%3A%2F%2Fmerchant.example%2Folive-oil"
    ),
)


def _envelope(locale: str) -> ShareEnvelope:
    name = "Olive oil tasting" if locale == "en" else "Cata de aceite de oliva"
    return ShareEnvelope(
        version=2,
        kind="tasting-share",
        payload=SharePayload(
            name=name,
            description="Compare aroma, bitterness, and balance.",
            products=[
                ShareProduct(
                    name="Olive Oil",
                    brand="Brand",
                    quantity="500 ml",
                    barcode="1234567890123",
                    note="Grassy and peppery.",
                    link=LINK,
                )
            ],
        ),
    )


@pytest.fixture()
def draft() -> TastingDraft:
    return TastingDraft(
        templateId="olive-oil",
        updatedAt="2026-12-11",
        theme="olive oil",
        locales={"en": _envelope("en"), "es": _envelope("es")},
        sources={
            "en": {
                "Olive Oil": [
                    SourcedNote(
                        text="Grassy and peppery.",
                        sourceUrl="https://example.com/review",
                    )
                ]
            }
        },
        reviewRequired=False,
    )
