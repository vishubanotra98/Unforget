# VIDEO_DOMAINS = {"instagram.com", "youtube.com", "youtu.be", "tiktok.com"}
from urllib.parse import urlparse

from extractors.x import extract_x_data
from extractors.reddit import extract_reddit_data
from extractors.instagram import extract_instagram_data


async def extract_url(url: str):
    host = urlparse(url).netloc.lower().removeprefix("www.")

    if host in {"x.com", "twitter.com"}:
        return await extract_x_data(url)
    if host.endswith("reddit.com") or host == "redd.it":
        return await extract_reddit_data(url)
    if host.endswith("instagram.com"):
        return await extract_instagram_data(url)
    # if any(host == d or host.endswith(f".{d}") for d in VIDEO_DOMAINS):
    #     return await extract_video(url)

    # return await extract_web(url)
