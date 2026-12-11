from __future__ import annotations

from tasting_populator.export import (
    export_draft,
    export_template,
    load_drafts,
    load_template,
    load_templates,
)
from tasting_populator.pipeline import to_template_definition


def test_template_round_trip_writes_current_version(draft, tmp_path):
    definition = to_template_definition(draft)
    path = export_template(definition, tmp_path / "olive-oil.json")
    assert load_template(path) == definition
    text = path.read_text()
    assert '"version": 2' in text
    assert "null" not in text


def test_drafts_are_not_loaded_as_templates(draft, tmp_path):
    export_template(to_template_definition(draft), tmp_path / "olive-oil.json")
    export_draft(draft, tmp_path / "olive-oil.draft.json")
    assert len(load_templates(tmp_path)) == 1
    assert len(load_drafts(tmp_path)) == 1
