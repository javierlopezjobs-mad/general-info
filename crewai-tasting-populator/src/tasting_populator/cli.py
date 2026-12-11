from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from dotenv import load_dotenv

from tasting_populator.catalog import build_catalog
from tasting_populator.config import PipelineConfig
from tasting_populator.export import export_draft, export_template, load_drafts, load_templates
from tasting_populator.models import TastingDraft
from tasting_populator.pipeline import ThemeRequest, generate_draft, to_template_definition
from tasting_populator.providers.registry import available_providers, create_provider
from tasting_populator.publish import publish_catalog
from tasting_populator.research import OffClient
from tasting_populator.validation import ValidationError


def _request_from_file(path: Path) -> ThemeRequest:
    data = json.loads(path.read_text(encoding="utf-8"))
    return ThemeRequest(
        theme_id=data["templateId"],
        query=data["query"],
        names=data["names"],
        descriptions=data.get("descriptions", {}),
        market=data.get("market"),
        markets=list(data.get("markets", [])),
        limit=int(data.get("limit", 10)),
        source_urls=data.get("sourceUrls", {}),
    )


def _drafts_from_directory(directory: Path) -> list[TastingDraft]:
    drafts = load_drafts(directory)
    if drafts:
        return drafts
    return [
        TastingDraft(
            templateId=definition.templateId,
            updatedAt=definition.updatedAt,
            theme=definition.templateId,
            locales=definition.locales,
            reviewRequired=False,
        )
        for definition in load_templates(directory)
    ]


def _cmd_generate(args: argparse.Namespace) -> int:
    config = PipelineConfig.from_env()
    request = _request_from_file(Path(args.request))
    provider = create_provider(args.provider or config.provider, config)
    default_markets = (
        None if request.markets or request.market else list(config.markets)
    )
    draft = generate_draft(
        request,
        provider,
        OffClient(),
        locales=tuple(args.locale or config.locales),
        min_confidence=args.min_confidence or config.min_confidence,
        markets=default_markets,
    )
    output = Path(args.output_dir)
    definition = to_template_definition(draft)
    export_template(definition, output / f"{draft.templateId}.json")
    export_draft(draft, output / f"{draft.templateId}.draft.json")
    review = " (requires review)" if draft.reviewRequired else ""
    print(f"generated {draft.templateId} with {len(definition.locales)} locale(s){review}")
    return 0


def _cmd_catalog(args: argparse.Namespace) -> int:
    drafts = _drafts_from_directory(Path(args.templates))
    if not drafts:
        raise ValidationError(f"no templates or drafts found in {args.templates}")
    build_catalog(drafts, args.site_url, Path(args.output), staging=args.staging)
    print(f"built catalog with {len(drafts)} tasting(s) in {args.output}")
    return 0


def _cmd_publish(args: argparse.Namespace) -> int:
    drafts = _drafts_from_directory(Path(args.templates))
    if not drafts:
        raise ValidationError(f"no templates or drafts found in {args.templates}")
    result = publish_catalog(
        drafts,
        site_url=args.site_url,
        output_dir=Path(args.output),
        project=args.project,
        approved=args.approved,
        dry_run=args.dry_run,
        staging=args.staging,
    )
    state = "deployed" if result.deployed else "built locally"
    print(f"{state}: {result.output_dir}")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="tasting-populator")
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("providers", help="list registered providers")

    generate = sub.add_parser("generate", help="generate a tasting draft")
    generate.add_argument("--request", required=True, help="path to a JSON theme request")
    generate.add_argument("--output-dir", default="output/templates")
    generate.add_argument("--provider")
    generate.add_argument("--locale", action="append")
    generate.add_argument("--min-confidence", type=float)
    generate.set_defaults(func=_cmd_generate)

    catalog = sub.add_parser("catalog", help="render the static Cloudflare Pages catalog")
    catalog.add_argument("--templates", default="output/templates")
    catalog.add_argument("--site-url", required=True)
    catalog.add_argument("--output", default="output/site")
    catalog.add_argument("--staging", action="store_true")
    catalog.set_defaults(func=_cmd_catalog)

    publish = sub.add_parser("publish", help="build and deploy the catalog to Cloudflare Pages")
    publish.add_argument("--templates", default="output/templates")
    publish.add_argument("--site-url", required=True)
    publish.add_argument("--output", default="output/site")
    publish.add_argument("--project", default="")
    publish.add_argument("--approved", action="store_true")
    publish.add_argument("--dry-run", action="store_true")
    publish.add_argument("--staging", action="store_true")
    publish.set_defaults(func=_cmd_publish)
    return parser


def _load_env() -> None:
    candidates = (
        Path.cwd() / ".env",
        Path(__file__).resolve().parents[2] / ".env",
    )
    for path in candidates:
        if path.exists():
            load_dotenv(path)
            return


def main(argv: list[str] | None = None) -> int:
    _load_env()
    parser = build_parser()
    args = parser.parse_args(argv)
    if args.command == "providers":
        print("\n".join(available_providers()))
        return 0
    try:
        return args.func(args)
    except (ValidationError, ValueError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
