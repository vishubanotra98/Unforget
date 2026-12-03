from urllib.parse import urlparse
from .base import ExtractedContent
from .x import extract_x
from .reddit import extract_reddit
from .web import extract_web
from .video import extract_video

VIDEO_DOMAINS = {"instagram.com", "youtube.com", "youtu.be", "tiktok.com"}


async def extract_url(url: str) -> ExtractedContent:
    host = urlparse(url).netloc.lower().removeprefix("www.")

    if host in {"x.com", "twitter.com"}:
        return await extract_x(url)
    if host.endswith("reddit.com") or host == "redd.it":
        return await extract_reddit(url)
    if any(host == d or host.endswith(f".{d}") for d in VIDEO_DOMAINS):
        return await extract_video(url)

    return await extract_web(url)
