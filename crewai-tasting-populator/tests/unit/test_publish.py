from __future__ import annotations

import subprocess

import pytest

from tasting_populator.publish import publish_catalog
from tasting_populator.validation import ValidationError

SITE = "https://tastings.example.com"


def test_publish_requires_approval(draft, tmp_path):
    with pytest.raises(ValidationError, match="approval"):
        publish_catalog([draft], site_url=SITE, output_dir=tmp_path)


def test_dry_run_builds_locally_without_deploying(draft, tmp_path):
    result = publish_catalog(
        [draft], site_url=SITE, output_dir=tmp_path, approved=True, dry_run=True
    )
    assert result.deployed is False
    assert (tmp_path / "manifest.json").exists()


def test_publish_uses_wrangler_direct_upload(draft, tmp_path):
    calls: list[list[str]] = []

    def runner(command, check):
        calls.append(command)
        return subprocess.CompletedProcess(command, 0)

    result = publish_catalog(
        [draft],
        site_url=SITE,
        output_dir=tmp_path,
        approved=True,
        project="tasting-catalog",
        runner=runner,
    )
    assert result.deployed is True
    assert calls
    assert calls[0][:3] == ["npx", "--yes", "wrangler"]
    assert "--project-name" in calls[0]
    assert (tmp_path / "manifest.json").exists()


def test_failed_deploy_leaves_existing_output_untouched(draft, tmp_path):
    sentinel = tmp_path / "keep.txt"
    sentinel.write_text("old published state")

    def runner(command, check):
        raise subprocess.CalledProcessError(1, command)

    with pytest.raises(subprocess.CalledProcessError):
        publish_catalog(
            [draft],
            site_url=SITE,
            output_dir=tmp_path,
            approved=True,
            project="tasting-catalog",
            runner=runner,
        )

    assert sentinel.read_text() == "old published state"
    assert not (tmp_path / "manifest.json").exists()


def test_staging_does_not_deploy_review_drafts(draft, tmp_path):
    reviewed = draft.model_copy(update={"reviewRequired": True})
    result = publish_catalog(
        [reviewed],
        site_url=SITE,
        output_dir=tmp_path,
        staging=True,
        project="tasting-catalog",
    )
    assert result.deployed is False
    page = (tmp_path / "en" / "tastings" / "olive-oil.html").read_text()
    assert "noindex" in page
