import httpx
import trafilatura
from .base import ExtractedContent


async def extract_web(url: str) -> ExtractedContent:
    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
        resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"})
        resp.raise_for_status()

    text = trafilatura.extract(resp.text, include_comments=False) or ""
    meta = trafilatura.extract_metadata(resp.text)

    if not text.strip():
        raise ValueError("Could not extract readable text from webpage")

    return ExtractedContent(
        url=url,
        platform="web",
        title=meta.title if meta else None,
        author=meta.author if meta else None,
        text=text,
    )
