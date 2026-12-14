import os
import httpx
from dotenv import load_dotenv
import re

from urllib.parse import urlparse
from core.exceptions import (
    InvalidURLError,
    UpstreamTimeoutError,
    UpstreamProviderError,
    PostNotFoundError,
    UpstreamRateLimitError,
    ExtractorError,
)
from schemas.model import ExtractionResponse
from enricher import enricher_text


def is_reddit(url: str) -> bool:
    try:
        host = urlparse(url.strip()).hostname
    except ValueError:
        return False
    if not host:
        return False
    host = host.lower()
    return host == "reddit.com" or host.endswith(".reddit.com") or host == "redd.it"


load_dotenv()

FETCH_LAYER_TOKEN = os.getenv("FETCH_LAYER_API_KEY")
FETCH_LAYER_REDDIT_URL = "https://api.fetchlayer.dev/reddit/post"
IGNORED_AUTHORS = {"[deleted]", "[removed]"}


def _normalize_reddit_post(data: dict) -> ExtractionResponse:
    title = (data.get("title") or "").strip() or None
    author = data.get("author")
    if author in IGNORED_AUTHORS:
        author = None

    parts: list[str] = []

    subreddit = data.get("subredditPrefixed")
    if subreddit:
        parts.append(f"Subreddit: {subreddit}")

    body_text = (data.get("bodyText") or data.get("bodyMarkdown") or "").strip()
    if body_text:
        parts.append(body_text)

    media_items = data.get("media") or []
    if media_items:
        for item in media_items:
            if item.get("url"):
                kind = (item.get("kind") or "media").capitalize()
                parts.append(f"{kind}: {item['url']}")
    elif data.get("linkUrl") and data.get("postType") != "self":
        parts.append(f"Link: {data['linkUrl']}")

    body = "\n\n".join(parts) if parts else (title or "")
    if not body:
        raise ExtractorError("Reddit post has no extractable content.")

    return ExtractionResponse(
        title=title,
        body=body,
        platform=data.get("transport") or "reddit",
        author=author,
    )


async def extract_reddit_data(url: str):
    if not is_reddit(url=url):
        raise InvalidURLError("Please provide a valid Reddit post URL.")

    if not FETCH_LAYER_TOKEN:
        raise ExtractorError("FETCH_LAYER_TOKEN is not configured.")

    headers = {
        "Authorization": f"Bearer {FETCH_LAYER_TOKEN}",
        "Content-Type": "application/json",
    }
    payload = {
        "url": url,
        "pages": 1,
        "depth": 1,
        "commentLimit": 1,
    }

    try:
        async with httpx.AsyncClient(headers=headers, timeout=20.0) as client:
            response = await client.post(FETCH_LAYER_REDDIT_URL, json=payload)
            response.raise_for_status()
            data = response.json()
    except httpx.TimeoutException as exc:
        raise UpstreamTimeoutError(
            "Timed out while fetching Reddit post.", detail=str(exc)
        ) from exc
    except httpx.HTTPStatusError as exc:
        status = exc.response.status_code
        if status == 404:
            raise PostNotFoundError(
                "Reddit post not found or unavailable.", detail=str(exc)
            ) from exc
        if status == 429:
            raise UpstreamRateLimitError(
                "FetchLayer rate limit exceeded.", detail=str(exc)
            ) from exc
        raise UpstreamProviderError(
            f"FetchLayer failed with status {status}.", detail=str(exc)
        ) from exc
    except (httpx.RequestError, ValueError) as exc:
        raise UpstreamProviderError(
            "Failed to fetch or parse Reddit post.", detail=str(exc)
        ) from exc

    if data.get("removed") or data.get("removedByCategory"):
        raise PostNotFoundError("This Reddit post has been removed.")

    normalized = _normalize_reddit_post(data)
    enriched_res = await enricher_text(normalized)
    return enriched_res
