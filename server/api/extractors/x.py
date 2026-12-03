import re
import httpx
from .base import ExtractedContent

TWEET_RE = re.compile(
    r"(?:https?://)?(?:www\.)?(?:x\.com|twitter\.com)/([^/]+)/status/(\d+)"
)

HEADERS = {
    "User-Agent": "UnforgetBookmarkBot/1.0 (+https://github.com/unforget)",
    "Accept": "application/json",
}


async def extract_x(url: str) -> ExtractedContent:
    match = TWEET_RE.search(url)
    if not match:
        raise ValueError("Invalid X/Twitter URL")

    user, tweet_id = match.groups()

    async with httpx.AsyncClient(timeout=10.0, headers=HEADERS) as client:
        resp = await client.get(f"https://api.fxtwitter.com/{user}/status/{tweet_id}")
        if resp.status_code == 200:
            tweet = resp.json()["tweet"]
            author = f"@{tweet['author']['screen_name']}"
            parts = [tweet.get("text", "")]
            if quote := tweet.get("quote"):
                parts.append(
                    f"Quoted (@{quote['author']['screen_name']}): {quote.get('text', '')}"
                )
            return ExtractedContent(
                url=url,
                platform="x",
                title=f"Post by {author}",
                author=author,
                text="\n\n".join(filter(None, parts)),
            )

        # Fallback to vxtwitter if fxtwitter returns 403/429
        vx = await client.get(f"https://api.vxtwitter.com/{user}/status/{tweet_id}")
        vx.raise_for_status()
        data = vx.json()
        author = f"@{data.get('user_screen_name', user)}"
        return ExtractedContent(
            url=url,
            platform="x",
            title=f"Post by {author}",
            author=author,
            text=data.get("text", ""),
        )
