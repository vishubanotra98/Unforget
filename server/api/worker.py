# import asyncio
# import os
# from celery import Celery
# from dotenv import load_dotenv

# import sys
# from pathlib import Path

# sys.path.insert(0, str(Path(__file__).resolve().parent))

# load_dotenv()

# celery_app = Celery(
#     "bookmarks",
#     broker=os.environ["REDIS_URL"],
#     backend=os.environ["REDIS_URL"],
# )


# @celery_app.task(name="process_link")
# def process_link(url: str) -> dict:
#     from extractors.router import extract_url
#     from enricher import enrich_content

#     async def _run() -> dict:
#         extracted = await extract_url(url)
#         enriched = await enrich_content(extracted)
#         return {
#             "extracted": extracted.model_dump(),
#             "enriched": enriched.model_dump(),
#         }

#     return asyncio.run(_run())
