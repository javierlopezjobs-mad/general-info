from __future__ import annotations

import json
from pathlib import Path

from tasting_populator.models import TemplateDefinition, TastingDraft


def export_template(definition: TemplateDefinition, target: Path) -> Path:
    """Write the template JSON consumed by the app.

    Pretty-printed with a trailing newline so diffs stay readable and the file
    is stable for content hashing.
    """
    target.parent.mkdir(parents=True, exist_ok=True)
    data = definition.model_dump(mode="json", exclude_none=True)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target


def export_draft(draft: TastingDraft, target: Path) -> Path:
    """Write the richer draft, including evidence and sources, for catalog rebuilds."""
    target.parent.mkdir(parents=True, exist_ok=True)
    data = draft.model_dump(mode="json", exclude_none=True)
    target.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return target


def load_template(path: Path) -> TemplateDefinition:
    return TemplateDefinition.model_validate_json(path.read_text(encoding="utf-8"))


def load_draft(path: Path) -> TastingDraft:
    return TastingDraft.model_validate_json(path.read_text(encoding="utf-8"))


def load_templates(directory: Path) -> list[TemplateDefinition]:
    if not directory.exists():
        return []
    return [
        load_template(path)
        for path in sorted(directory.glob("*.json"))
        if not path.name.endswith(".draft.json")
    ]


def load_drafts(directory: Path) -> list[TastingDraft]:
    if not directory.exists():
        return []
    return [load_draft(path) for path in sorted(directory.glob("*.draft.json"))]

