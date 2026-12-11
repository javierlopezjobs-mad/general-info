from __future__ import annotations

import pytest

from tasting_populator.models import CommerceLink, TemplateDefinition
from tasting_populator.validation import (
    ValidationError,
    assert_publishable,
    link_is_acceptable,
    sanitize_link,
    validate_template,
)


def test_link_requires_http_url():
    with pytest.raises(Exception):
        CommerceLink(provider="awin", url="javascript:alert(1)")


def test_link_length_cap():
    link = CommerceLink(provider="awin", url="https://example.com/" + "a" * 2050)
    assert link_is_acceptable(link) is False
    assert sanitize_link(link) is None


def test_invalid_provider_id_is_rejected():
    link = CommerceLink(provider="Awin Store", url="https://example.com/x")
    assert link_is_acceptable(link) is False


def test_validate_template_rejects_wrong_version(draft):
    definition = TemplateDefinition(
        templateId=draft.templateId,
        updatedAt=draft.updatedAt,
        locales={"en": draft.locales["en"].model_copy(update={"version": 3})},
    )
    with pytest.raises(ValidationError, match="version"):
        validate_template(definition)


def test_assert_publishable_requires_review_and_approval(draft):
    reviewed = draft.model_copy(update={"reviewRequired": True})
    with pytest.raises(ValidationError, match="review"):
        assert_publishable(reviewed, approved=True)
    with pytest.raises(ValidationError, match="approved"):
        assert_publishable(draft, approved=False)
    assert_publishable(draft, approved=True)
