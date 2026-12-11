from __future__ import annotations

import re

from tasting_populator.models import (
    SHARE_VERSION,
    CommerceLink,
    TemplateDefinition,
    TastingDraft,
)

MAX_LINK_URL_LENGTH = 2048
_PROVIDER_ID = re.compile(r"^[a-z0-9][a-z0-9._-]{0,63}$")


class ValidationError(ValueError):
    pass


def link_is_acceptable(link: CommerceLink) -> bool:
    if not _PROVIDER_ID.match(link.provider):
        return False
    url = str(link.url)
    if not url.lower().startswith(("http://", "https://")):
        return False
    return len(url) <= MAX_LINK_URL_LENGTH


def sanitize_link(link: CommerceLink | None) -> CommerceLink | None:
    if link is None:
        return None
    return link if link_is_acceptable(link) else None


def validate_template(definition: TemplateDefinition) -> None:
    if not definition.locales:
        raise ValidationError("template has no locales")
    for locale, envelope in definition.locales.items():
        if envelope.kind != "tasting-share":
            raise ValidationError(f"{locale}: unexpected kind {envelope.kind!r}")
        if envelope.version != SHARE_VERSION:
            raise ValidationError(
                f"{locale}: envelope version {envelope.version} does not match {SHARE_VERSION}"
            )
        payload = envelope.payload
        if not payload.name.strip():
            raise ValidationError(f"{locale}: payload name is empty")
        for product in payload.products:
            if product.link is not None and not link_is_acceptable(product.link):
                raise ValidationError(
                    f"{locale}: product {product.name!r} has an unacceptable link"
                )
        if payload.basket is not None and not link_is_acceptable(payload.basket):
            raise ValidationError(f"{locale}: basket link is unacceptable")


def assert_publishable(draft: TastingDraft, approved: bool) -> None:
    if draft.reviewRequired:
        raise ValidationError(
            f"draft {draft.templateId!r} requires human review before publishing"
        )
    if not approved:
        raise ValidationError(
            f"draft {draft.templateId!r} is not marked approved; refusing to publish"
        )
