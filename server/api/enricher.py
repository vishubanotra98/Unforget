from typing import Literal
from pydantic import BaseModel, ConfigDict
from groq import AsyncGroq
from extractors.base import ExtractedContent


class EnrichedSave(BaseModel):
    model_config = ConfigDict(extra="forbid")

    tldr: str
    key_points: list[str]
    genre: str
    verdict: Literal["must_read", "worth_skimming", "skip_tldr_enough"]
    verdict_reason: str


async def enrich_content(content: ExtractedContent) -> EnrichedSave:
    client = AsyncGroq()
    clipped_text = content.text[:15_000]

    response = await client.chat.completions.create(
        model="openai/gpt-oss-20b",
        messages=[
            {
                "role": "system",
                "content": (
                    "You analyze saved bookmarks (articles, tweets, Reddit threads, videos). "
                    "Return a crisp 1-2 sentence TL;DR, 3-5 concrete key points, a short genre tag, "
                    "and an honest verdict on whether the user needs to open the original link."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Platform: {content.platform}\n"
                    f"Title: {content.title}\n"
                    f"Author: {content.author}\n\n"
                    f"{clipped_text}"
                ),
            },
        ],
        response_format={
            "type": "json_schema",
            "json_schema": {
                "name": "enriched_save",
                "strict": True,
                "schema": EnrichedSave.model_json_schema(),
            },
        },
    )
    return EnrichedSave.model_validate_json(response.choices[0].message.content)
