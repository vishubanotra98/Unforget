import re
from constants.api_constants import build_fx_url, FxUrlPayload
import httpx
from core.exceptions import (
    InvalidURLError,
    UpstreamTimeoutError,
    UpstreamProviderError,
    PostNotFoundError,
    UpstreamRateLimitError,
)

from schemas.model import ExtractionResponse, EnrichedResponse
from enricher import enricher_text

TWEET_RE = re.compile(r"(?:x\.com|twitter\.com)/([^/]+)/status/(\d+)")


async def extract_x_data(url: str):
    match = TWEET_RE.search(url)

    if not match:
        raise InvalidURLError("Please provide a valid X/Twitter post URL.")

    user_name, status_id = match.groups()

    payload = FxUrlPayload(user_name=user_name, status_id=status_id)
    fx_url = build_fx_url(payload)

    headers = {"User-Agent": "UnforgetBot/0.1"}

    async with httpx.AsyncClient(headers=headers, timeout=10.0) as client:
        try:
            response = await client.get(fx_url)
            response.raise_for_status()
            structured_res = response.json()

        except httpx.TimeoutException as exc:
            raise UpstreamTimeoutError(
                "X took too long to respond. Please try again.",
                detail=f"FxTwitter timeout for {fx_url}",
            ) from exc

        except httpx.HTTPStatusError as exc:
            status = exc.response.status_code
            if status == 404:
                raise PostNotFoundError(
                    "This post was deleted, is private, or does not exist.",
                    detail=f"FxTwitter 404 for {fx_url}",
                ) from exc
            if status == 429:
                raise UpstreamRateLimitError(
                    "We are temporarily rate-limited by X. Please try again shortly.",
                    detail=f"FxTwitter 429 for {fx_url}",
                ) from exc
            raise UpstreamProviderError(
                "Could not fetch this post right now. Please try again later.",
                detail=f"FxTwitter returned HTTP {status} for {fx_url}",
            ) from exc

        except httpx.RequestError as exc:
            raise UpstreamProviderError(
                "Could not reach X right now. Please try again later.",
                detail=f"Network error for {fx_url}: {exc}",
            ) from exc

    if structured_res.get("code") != 200:
        raise UpstreamProviderError(
            "Could not fetch this post right now. Please try again later.",
            detail=f"FxTwitter payload code {structured_res.get('code')} for {fx_url}",
        )

    tweet_data = structured_res["tweet"]
    article = tweet_data.get("article")
    is_article = bool(article and article.get("id"))

    if is_article:
        blocks = article.get("content", {}).get("blocks") or []
        article_content = "\n".join(
            block["text"] for block in blocks if block.get("text")
        )
    else:
        article_content = ""

    print("Article Content: ", article_content)

    extracted = ExtractionResponse(
        title=article.get("title") if is_article else None,
        body=article_content if is_article else tweet_data.get("text", ""),
        author=tweet_data["author"]["screen_name"],
        platform="X/Twitter",
    )

    enriched_res = await enricher_text(extracted)
    return enriched_res
