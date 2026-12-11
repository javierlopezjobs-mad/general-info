from __future__ import annotations

import json
import os
from dataclasses import dataclass

DEFAULT_MARKETS = ("es",)


def _require(name: str) -> str:
    value = os.environ.get(name, "").strip()
    if not value:
        raise ValueError(f"{name} is required")
    return value


def _optional(name: str, default: str = "") -> str:
    value = os.environ.get(name)
    return value.strip() if value is not None and value.strip() else default


def _markets_from_env() -> tuple[str, ...]:
    raw = (
        _optional("TASTING_MARKETS")
        or _optional("AWIN_MARKETS")
        or _optional("AWIN_MARKET")
    )
    if not raw:
        return DEFAULT_MARKETS
    markets = tuple(part.strip() for part in raw.split(",") if part.strip())
    return markets or DEFAULT_MARKETS


def _feeds_from_env() -> tuple["AwinFeed", ...]:
    raw = _optional("AWIN_PRODUCT_FEEDS")
    if not raw:
        return ()
    try:
        entries = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError("AWIN_PRODUCT_FEEDS must be a JSON array") from exc
    if not isinstance(entries, list):
        raise ValueError("AWIN_PRODUCT_FEEDS must be a JSON array")
    feeds: list[AwinFeed] = []
    for entry in entries:
        if not isinstance(entry, dict) or not entry.get("url"):
            raise ValueError("each AWIN_PRODUCT_FEEDS entry needs a url")
        feeds.append(
            AwinFeed(
                url=str(entry["url"]).strip(),
                market=str(entry.get("market", "")).strip(),
            )
        )
    return tuple(feeds)


@dataclass(frozen=True)
class AwinFeed:
    url: str
    market: str = ""


@dataclass(frozen=True)
class AwinConfig:
    publisher_id: str
    access_token: str
    advertiser_id: str = ""
    markets: tuple[str, ...] = DEFAULT_MARKETS
    api_base: str = "https://api.awin.com"
    feed_url: str = ""
    feeds: tuple[AwinFeed, ...] = ()

    @classmethod
    def from_env(cls) -> "AwinConfig":
        return cls(
            publisher_id=_require("AWIN_PUBLISHER_ID"),
            access_token=_require("AWIN_ACCESS_TOKEN"),
            advertiser_id=_optional("AWIN_ADVERTISER_ID", ""),
            markets=_markets_from_env(),
            api_base=_optional("AWIN_API_BASE", "https://api.awin.com"),
            feed_url=_optional("AWIN_PRODUCT_FEED_URL", ""),
            feeds=_feeds_from_env(),
        )


@dataclass(frozen=True)
class PublicationConfig:
    publish: bool = False
    approved: bool = False
    site_url: str = "https://tastings.example.com"
    pages_project: str = ""
    output_dir: str = "output"

    @classmethod
    def from_env(cls) -> "PublicationConfig":
        return cls(
            publish=_optional("PUBLISH", "false").lower() == "true",
            approved=_optional("TASTING_APPROVED", "false").lower() == "true",
            site_url=_optional("CATALOG_SITE_URL", "https://tastings.example.com"),
            pages_project=_optional("CLOUDFLARE_PAGES_PROJECT", ""),
            output_dir=_optional("OUTPUT_DIR", "output"),
        )


@dataclass(frozen=True)
class PipelineConfig:
    provider: str = "awin"
    locales: tuple[str, ...] = ("en", "es")
    markets: tuple[str, ...] = DEFAULT_MARKETS
    min_confidence: float = 0.75
    contact: str = "hello@tasting.party"

    @classmethod
    def from_env(cls) -> "PipelineConfig":
        locales = tuple(
            part.strip() for part in _optional("TASTING_LOCALES", "en,es").split(",") if part.strip()
        )
        return cls(
            provider=_optional("PROVIDER", "awin"),
            locales=locales or ("en", "es"),
            markets=_markets_from_env(),
            min_confidence=float(_optional("MIN_MATCH_CONFIDENCE", "0.75")),
            contact=_optional("CATALOG_CONTACT", "hello@tasting.party"),
        )
