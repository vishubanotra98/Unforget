from pydantic import BaseModel, HttpUrl, ConfigDict


class SaveRequest(BaseModel):
    url: HttpUrl


class ExtractionResponse(BaseModel):
    title: str | None = None
    body: str
    platform: str
    author: str | None = None


class EnrichedResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enriched_title: str | None
    tldr: str
    category: str | None
    summary: str
