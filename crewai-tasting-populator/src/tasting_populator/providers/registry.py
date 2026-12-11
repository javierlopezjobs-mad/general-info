from __future__ import annotations

from collections.abc import Callable

from tasting_populator.config import AwinConfig, PipelineConfig
from tasting_populator.providers.awin import AwinProvider
from tasting_populator.providers.base import ProductProvider

ProviderFactory = Callable[[PipelineConfig], ProductProvider]

_REGISTRY: dict[str, ProviderFactory] = {}


def register_provider(provider_id: str, factory: ProviderFactory) -> None:
    _REGISTRY[provider_id] = factory


def available_providers() -> list[str]:
    return sorted(_REGISTRY)


def create_provider(provider_id: str, config: PipelineConfig) -> ProductProvider:
    try:
        factory = _REGISTRY[provider_id]
    except KeyError as exc:
        known = ", ".join(available_providers()) or "(none)"
        raise ValueError(f"unknown provider '{provider_id}'; available: {known}") from exc
    return factory(config)


def _build_awin(config: PipelineConfig) -> ProductProvider:
    return AwinProvider(AwinConfig.from_env())


register_provider("awin", _build_awin)
