from pydantic import BaseModel, HttpUrl, ConfigDict
from typing import Literal


class SaveRequest(BaseModel):
    url: HttpUrl


class ExtractionResponse(BaseModel):
    title: str | None = None
    body: str
    platform: str
    author: str | None = None


Category = Literal[
    "Software Engineering",
    "AI & ML",
    "Design",
    "Startups",
    "Finance",
    "Productivity",
    "Science",
    "Career",
    "News",
    "Culture",
    "Other",
]


class EnrichedResponse(BaseModel):
    model_config = ConfigDict(extra="forbid")

    enriched_title: str | None
    summary: str
    category: Category
