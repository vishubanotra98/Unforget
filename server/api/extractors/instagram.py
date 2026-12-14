# So an insta post can be a reel, image
# What i have to do is to extract the post data using Grok
# Download the post store in local and then feed it to the grok
# Make the embeddings of the data and store those in the Pg vector

import yt_dlp
from pathlib import Path
from urllib.parse import urlparse
from constants.api_constants import FETCH_LAYER_TOKEN
import tempfile
import asyncio
from dotenv import load_dotenv
from groq import AsyncGroq
import shutil
from schemas.model import ExtractionResponse
from enricher import enricher_text

load_dotenv()

# https://www.instagram.com/p/DgH2PcNDYt2/
# https://www.instagram.com/reels/DdXLupcTgGG

# app_id: The value of the X-IG-App-ID header used for API requests. Can be the actual ID number, ios, or web (default)
# api: Select one of graphql (default), legacy or syndication as the API for tweet extraction. Has no effect if logged in


def extract_audio(url):
    tmp_dir = Path(tempfile.mkdtemp())
    ydl_opts = {
        "format": "bestaudio/best",
        "outtmpl": str(tmp_dir / "audio.%(ext)s"),
        "quiet": True,
        "no_warnings": True,
        "postprocessors": [
            {
                "key": "FFmpegExtractAudio",
                "preferredcodec": "mp3",
                "preferredquality": "64",
            }
        ],
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url, download=True)
        audio_path = Path(ydl.prepare_filename(info)).with_suffix(".mp3")
    return info, audio_path, tmp_dir


async def extract_instagram_data(url: str):
    parsed = urlparse(url)
    paths = parsed.path.strip("/").split("/")

    info, audio_path, tmp_dir = await asyncio.to_thread(extract_audio, url)

    try:
        client = AsyncGroq()
        transcription = await client.audio.transcriptions.create(
            model="whisper-large-v3-turbo",
            file=audio_path,
            response_format="text",
        )

        print("transcription: ", transcription)

    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    title = (info.get("description") or "").strip()
    body = str(transcription).strip() 
    platform = info.get("extractor_key", "video").lower()
    author = info.get("uploader")

    transcripted_res = ExtractionResponse(
        title=title, body=body, platform=platform, author=author
    )

    enriched_res = await enricher_text(transcripted_res)

    return enriched_res
