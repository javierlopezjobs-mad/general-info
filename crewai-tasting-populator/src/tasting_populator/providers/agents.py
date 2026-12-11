from __future__ import annotations

from typing import Any

from tasting_populator.models import CandidateProduct
from tasting_populator.providers.base import ProductProvider


class ProviderSearchTool:
    """A provider-agnostic search tool.

    The pipeline and the agent only see ``search(query)``; the concrete provider
    stays behind the adapter so adding a provider never changes the tasting
    schema or the agent contract.
    """

    def __init__(self, provider: ProductProvider, market: str, limit: int = 10) -> None:
        self._provider = provider
        self._market = market
        self._limit = limit

    @property
    def name(self) -> str:
        return f"search_products_{self._provider.id}"

    @property
    def description(self) -> str:
        return (
            f"Search {self._provider.id} for candidate tasting products in the "
            f"{self._market} market. Returns provider product ids, names, brands, "
            "barcodes, and merchant URLs."
        )

    def run(self, query: str) -> list[dict[str, Any]]:
        products: list[CandidateProduct] = self._provider.search(
            query, self._market, self._limit
        )
        return [product.model_dump(mode="json") for product in products]

    def to_crewai_tool(self) -> Any:
        try:
            from crewai.tools import Tool
        except ImportError as exc:  # pragma: no cover - optional dependency
            raise RuntimeError(
                "crewai is not installed; install the 'crew' extra to build agents"
            ) from exc
        return Tool(name=self.name, description=self.description, func=self.run)


def build_provider_agent(
    provider: ProductProvider,
    market: str,
    limit: int = 10,
    llm: Any | None = None,
) -> Any:
    """Build a CrewAI agent dedicated to one provider.

    Kept lazy so the core pipeline, providers, and tests work without CrewAI
    installed.
    """
    try:
        from crewai import Agent
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise RuntimeError(
            "crewai is not installed; install the 'crew' extra to build agents"
        ) from exc
    tool = ProviderSearchTool(provider, market, limit)
    return Agent(
        role=f"{provider.id} product researcher",
        goal=f"Find tasting-relevant products in the {market} market via {provider.id}",
        backstory=(
            "You search a single affiliate provider and return products with "
            "their provider identifiers, evidence, and URLs. You do not invent "
            "products or links."
        ),
        tools=[tool.to_crewai_tool()],
        llm=llm,
        verbose=False,
    )
