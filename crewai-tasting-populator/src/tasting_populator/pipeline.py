from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass, field
from datetime import date

from tasting_populator.models import (
    SHARE_VERSION,
    CandidateProduct,
    CommerceLink,
    DraftProduct,
    LocaleCode,
    ProductEvidence,
    ShareEnvelope,
    SharePayload,
    ShareProduct,
    SourcedNote,
    TemplateDefinition,
    TastingDraft,
)
from tasting_populator.providers.base import ProductProvider
from tasting_populator.research import OffClient, collect_notes, verify_against_open_food_facts


@dataclass
class ThemeRequest:
    theme_id: str
    query: str
    names: dict[str, str]
    descriptions: dict[str, str] = field(default_factory=dict)
    market: str = "es"
    limit: int = 10
    source_urls: dict[str, dict[str, list[str]]] = field(default_factory=dict)
    """locale -> product name -> source URLs used to collect that locale's notes."""


def _today() -> str:
    return date.today().isoformat()


def _product_fields(candidate: CandidateProduct, link: CommerceLink | None) -> dict:
    return {
        "name": candidate.name,
        "brand": candidate.brand,
        "quantity": None,
        "barcode": candidate.barcode,
        "link": link,
    }


NoteCollector = Callable[[str, Sequence[str]], list[SourcedNote]]


def generate_draft(
    request: ThemeRequest,
    provider: ProductProvider,
    off_client: OffClient,
    locales: tuple[str, ...] = ("en", "es"),
    min_confidence: float = 0.75,
    note_collector: NoteCollector | None = None,
) -> TastingDraft:
    candidates = provider.search(request.query, request.market, request.limit)
    links = {candidate.name: provider.build_product_link(candidate) for candidate in candidates}
    basket = provider.build_basket_link(candidates)

    evidence: list[ProductEvidence] = []
    for candidate in candidates:
        evidence.append(
            verify_against_open_food_facts(candidate, off_client, min_confidence)
        )
    review_required = any(item.reviewRequired for item in evidence)

    envelopes: dict[LocaleCode, ShareEnvelope] = {}
    sources: dict[str, dict[str, list]] = {}
    for locale in locales:
        products: list[ShareProduct] = []
        locale_source_map: dict[str, list] = {}
        for candidate in candidates:
            fields = _product_fields(candidate, links.get(candidate.name))
            locale_sources = request.source_urls.get(locale, {}).get(candidate.name, [])
            collector = note_collector or collect_notes
            notes = collector(candidate.name, locale_sources) if locale_sources else []
            if notes:
                locale_source_map[candidate.name] = notes
            note = notes[0].text if notes else None
            products.append(ShareProduct(**fields, note=note))
        sources[locale] = locale_source_map
        payload = SharePayload(
            name=request.names.get(locale, request.names.get("en", request.theme_id)),
            description=request.descriptions.get(locale),
            products=products,
            basket=basket,
        )
        envelopes[locale] = ShareEnvelope(
            version=SHARE_VERSION, kind="tasting-share", payload=payload
        )

    return TastingDraft(
        templateId=request.theme_id,
        updatedAt=_today(),
        theme=request.query,
        locales=envelopes,
        evidence=evidence,
        sources=sources,
        reviewRequired=review_required,
    )


def to_template_definition(draft: TastingDraft) -> TemplateDefinition:
    return TemplateDefinition(
        templateId=draft.templateId,
        updatedAt=draft.updatedAt or _today(),
        locales=draft.locales,
    )


def candidate_to_draft_product(
    candidate: CandidateProduct,
    link: CommerceLink | None,
    note: str | None,
    evidence: ProductEvidence | None,
) -> DraftProduct:
    return DraftProduct(
        name=candidate.name,
        brand=candidate.brand,
        barcode=candidate.barcode,
        link=link,
        note=note,
        evidence=evidence,
    )
