import os
import httpx
from dotenv import load_dotenv
import re

from urllib.parse import urlparse
from core.exceptions import InvalidURLError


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

TWEET_RE = re.compile(r"(?:x\.com|twitter\.com)/([^/]+)/status/(\d+)")


async def extract_reddit_data(url: str) -> dict:
    if not is_reddit(url=url):
        raise InvalidURLError("Please provide a valid X/Twitter post URL.")

    headers = {
        "Authorization": f"Bearer {FETCH_LAYER_TOKEN}",
        "Content-Type": "application/json",
    }
    async with httpx.AsyncClient(headers=headers, timeout=20.0) as client:
        payload = {"url": url, "pages": 1, "depth": 2, "commentLimit": 1}
        response = await client.post(
            "https://api.fetchlayer.dev/reddit/post", json=payload
        )
        return response.json()
