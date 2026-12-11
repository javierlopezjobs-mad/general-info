from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator

ProviderId = Literal["awin"]
LocaleCode = Literal["en", "es"]

# Matches the Tasting Partner share/storage format version the app accepts.
SHARE_VERSION = 2


class CommerceLink(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str = Field(min_length=1)
    url: HttpUrl

    @field_validator("url")
    @classmethod
    def https_only(cls, value: HttpUrl) -> HttpUrl:
        if value.scheme not in {"http", "https"}:
            raise ValueError("url scheme must be http or https")
        return value


class ShareProduct(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    brand: str | None = None
    quantity: str | None = None
    barcode: str | None = None
    note: str | None = None
    link: CommerceLink | None = None


class SharePayload(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    date: int | None = None
    description: str | None = None
    products: list[ShareProduct] = Field(default_factory=list)
    basket: CommerceLink | None = None


class ShareEnvelope(BaseModel):
    model_config = ConfigDict(extra="forbid")

    version: int = Field(ge=1)
    kind: Literal["tasting-share"]
    payload: SharePayload


class TemplateDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    templateId: str = Field(min_length=1)
    updatedAt: str = Field(min_length=1)
    locales: dict[LocaleCode, ShareEnvelope]


class CandidateProduct(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    providerProductId: str | None = None
    name: str
    brand: str | None = None
    url: HttpUrl | None = None
    barcode: str | None = None
    merchant: str | None = None
    merchantId: str | None = None


class ProductEvidence(BaseModel):
    model_config = ConfigDict(extra="forbid")

    provider: str
    providerProductId: str | None = None
    providerUrl: HttpUrl | None = None
    offCode: str | None = None
    offUrl: HttpUrl | None = None
    confidence: float = Field(ge=0.0, le=1.0)
    reviewRequired: bool = False


class SourcedNote(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str
    sourceUrl: HttpUrl
    sourceTitle: str | None = None


class DraftProduct(ShareProduct):
    evidence: ProductEvidence | None = None
    sources: list[SourcedNote] = Field(default_factory=list)


class TastingDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    templateId: str
    updatedAt: str
    theme: str
    locales: dict[LocaleCode, ShareEnvelope]
    evidence: list[ProductEvidence] = Field(default_factory=list)
    sources: dict[str, dict[str, list[SourcedNote]]] = Field(default_factory=dict)
    reviewRequired: bool = False
