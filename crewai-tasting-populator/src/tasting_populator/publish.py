from __future__ import annotations

import shutil
import subprocess
import tempfile
from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from tasting_populator.catalog import build_catalog
from tasting_populator.models import TastingDraft
from tasting_populator.validation import ValidationError

CommandRunner = Callable[..., subprocess.CompletedProcess]


@dataclass(frozen=True)
class PublishResult:
    output_dir: Path
    deployed: bool
    command: list[str] | None


def publish_catalog(
    drafts: Sequence[TastingDraft],
    *,
    site_url: str,
    output_dir: Path,
    project: str = "",
    approved: bool = False,
    dry_run: bool = False,
    staging: bool = False,
    runner: CommandRunner | None = None,
) -> PublishResult:
    """Build the catalog in a temporary directory, then publish atomically.

    Existing output is only replaced after a successful build and deploy, so a
    validation or upload failure leaves the currently published files intact.
    """
    if not approved and not staging:
        raise ValidationError(
            "refusing to publish without approval; pass approved=True or staging=True"
        )

    output_dir = output_dir.resolve()
    with tempfile.TemporaryDirectory(prefix="tasting-catalog-") as tmp:
        staging_dir = Path(tmp)
        build_catalog(drafts, site_url, staging_dir, staging=staging)
        command: list[str] | None = None
        if project and not dry_run and not staging:
            command = [
                "npx",
                "--yes",
                "wrangler",
                "pages",
                "deploy",
                str(staging_dir),
                "--project-name",
                project,
            ]
            run = runner or subprocess.run
            run(command, check=True)
        _replace_tree(staging_dir, output_dir)
    return PublishResult(output_dir=output_dir, deployed=command is not None, command=command)


def _replace_tree(source: Path, target: Path) -> None:
    target.mkdir(parents=True, exist_ok=True)
    for child in target.iterdir():
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()
    for child in source.iterdir():
        destination = target / child.name
        if child.is_dir():
            shutil.copytree(child, destination)
        else:
            shutil.copy2(child, destination)
