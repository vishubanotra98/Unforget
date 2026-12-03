import httpx
from .base import ExtractedContent

HEADERS = {"User-Agent": "BookmarkEngine/1.0 (by /u/bookmark_dev)"}


async def extract_reddit(url: str) -> ExtractedContent:
    clean_url = url.split("?")[0].rstrip("/")
    json_url = f"{clean_url}.json?raw_json=1"

    async with httpx.AsyncClient(
        timeout=10.0, headers=HEADERS, follow_redirects=True
    ) as client:
        resp = await client.get(json_url)
        resp.raise_for_status()
        data = resp.json()

    post = data[0]["data"]["children"][0]["data"]
    comments_raw = data[1]["data"]["children"]

    top_comments = [
        c["data"]["body"]
        for c in comments_raw[:5]
        if c.get("kind") == "t1" and c["data"].get("body")
    ]

    parts = [post.get("title", ""), post.get("selftext", "")]
    if top_comments:
        parts.append("Top Comments:\n" + "\n---\n".join(top_comments))

    return ExtractedContent(
        url=url,
        platform="reddit",
        title=post.get("title"),
        author=f"u/{post.get('author')}",
        text="\n\n".join(filter(None, parts)),
    )
