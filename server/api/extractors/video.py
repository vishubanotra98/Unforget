import asyncio
import shutil
import tempfile
from pathlib import Path
import yt_dlp
from groq import AsyncGroq
from .base import ExtractedContent


def _download_audio(url: str) -> tuple[Path, Path, dict]:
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
    return tmp_dir, audio_path, info


async def extract_video(url: str) -> ExtractedContent:
    tmp_dir, audio_path, info = await asyncio.to_thread(_download_audio, url)
    try:
        client = AsyncGroq()
        transcription = await client.audio.transcriptions.create(
            model="whisper-large-v3-turbo",
            file=audio_path,
            response_format="text",
        )
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)

    caption = (info.get("description") or "").strip()
    transcript = str(transcription).strip()

    parts = []
    if caption:
        parts.append(f"Caption:\n{caption}")
    if transcript:
        parts.append(f"Transcript:\n{transcript}")

    return ExtractedContent(
        url=url,
        platform=info.get("extractor_key", "video").lower(),
        title=info.get("title"),
        author=info.get("uploader"),
        text="\n\n".join(parts),
    )
