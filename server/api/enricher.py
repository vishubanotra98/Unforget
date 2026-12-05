import groq
from dotenv import load_dotenv
from groq import AsyncGroq
from pydantic import ValidationError

from core.exceptions import (
    EnrichmentOutputError,
    EnrichmentProviderError,
    EnrichmentRateLimitError,
    EnrichmentTimeoutError,
)
from schemas.model import EnrichedResponse, ExtractionResponse

load_dotenv()

MAX_BODY_CHARS = 12_000
client: AsyncGroq | None = None


def get_client() -> AsyncGroq:
    global client
    if client is None:
        client = AsyncGroq()
    return client


def trim_body(text: str, max_chars: int = MAX_BODY_CHARS) -> str:
    if not text or len(text) <= max_chars:
        return text or ""

    head = int(max_chars * 0.75)
    tail = max_chars - head
    return f"{text[:head]}\n\n[...middle section trimmed...]\n\n{text[-tail:]}"


ALLOWED_CATEGORIES = (
    "Software Engineering, AI & ML, Design, Startups, Finance, "
    "Productivity, Science, Career, News, Culture, Other"
)

SYSTEM_PROMPT = f"""You are an expert editor for Unforget, a read-it-later app.
Analyze the saved post or article and return ONLY a valid JSON object with these exact keys: "enriched_title", "summary", and "category".

Fields:
- enriched_title:
  - If the input Title is "None" or empty, write a crisp, descriptive headline (5-10 words) capturing the core subject. No clickbait, no quotes, no trailing period.
  - If a non-empty Title is already provided, you MUST return null.
- summary:
  - Write a complete, self-contained summary in 3-4 concise sentences (1-2 sentences for very short posts).
  - Sentence 1: A punchy standalone hook stating the core thesis.
  - Middle sentences: The key supporting arguments, framework, or facts.
  - Final sentence: A clear, concrete closing takeaway that wraps up the piece—never leave it open-ended or trailing off.
  - Write directly. Never use filler openers like "This post discusses", "The article argues", or "The author explains".
  - Stay strictly faithful to the source text without inventing details or mentioning any trimmed sections.
- category:
  - Choose exactly one category from this list: {ALLOWED_CATEGORIES}.
  - Use "Other" only if none of the specific categories clearly fit."""


MODELS = [
    (
        "qwen/qwen3.8-27b",
        {"reasoning_effort": "none", "max_completion_tokens": 700},
        False,  # json_object avoids Qwen's ~500-char json_schema cutoff
    ),
    (
        "openai/gpt-oss-20b",
        {
            "reasoning_effort": "low",
            "reasoning_format": "hidden",
            "max_completion_tokens": 1200,
        },
        True,  # strict json_schema
    ),
    (
        "openai/gpt-oss-120b",
        {
            "reasoning_effort": "low",
            "reasoning_format": "hidden",
            "max_completion_tokens": 1200,
        },
        True,
    ),
]


async def enricher_text(content: ExtractionResponse) -> dict:
    has_title = bool(content.title and content.title.strip())
    body = trim_body(content.body)

    if not body.strip():
        raise EnrichmentOutputError(
            "Cannot summarize an empty post.",
            detail="ExtractionResponse.body was empty",
        )

    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {
            "role": "user",
            "content": (
                f"Title: {content.title.strip() if has_title else 'None'}\n"
                f"Platform: {content.platform}\n"
                f"Author: {content.author}\n\n"
                f"Body:\n{body}"
            ),
        },
    ]

    schema = EnrichedResponse.model_json_schema()
    last_err: Exception | None = None

    for model, extra_params, use_json_schema in MODELS:
        if use_json_schema:
            response_format = {
                "type": "json_schema",
                "json_schema": {
                    "name": "enriched_text_response",
                    "strict": True,
                    "schema": schema,
                },
            }
        else:
            response_format = {"type": "json_object"}

        try:
            response = await get_client().chat.completions.create(
                model=model,
                timeout=20.0,
                messages=messages,
                response_format=response_format,
                **extra_params,
            )

        except groq.RateLimitError as exc:
            last_err = exc
            continue

        except groq.BadRequestError as exc:
            err_code = (
                exc.body.get("error", {}).get("code")
                if isinstance(exc.body, dict)
                else None
            )

            if err_code == "json_validate_failed":
                last_err = exc
                continue

            raise EnrichmentProviderError(
                "Could not process this post for summarization.",
                detail=f"Groq 400 on {model}: {exc.body or exc}",
            ) from exc

        except groq.APITimeoutError as exc:
            raise EnrichmentTimeoutError(
                "AI summarization took too long. Please try again.",
                detail=f"Groq timeout on {model}: {exc}",
            ) from exc

        except groq.AuthenticationError as exc:
            raise EnrichmentProviderError(
                "AI summarization is temporarily unavailable.",
                detail=f"Groq auth failed (check GROQ_API_KEY): {exc}",
            ) from exc

        except (groq.APIStatusError, groq.APIConnectionError) as exc:
            raise EnrichmentProviderError(
                "AI summarization service is temporarily unavailable.",
                detail=f"Groq upstream failure on {model}: {exc}",
            ) from exc

        choice = response.choices[0]

        if choice.finish_reason == "length":
            last_err = ValueError(f"Output truncated on {model}")
            continue

        raw_content = choice.message.content

        if not raw_content:
            last_err = ValueError(f"Empty message content from {model}")
            continue

        try:
            result = EnrichedResponse.model_validate_json(raw_content)
        except ValidationError as exc:
            last_err = exc
            continue

        return {
            "title": content.title.strip() if has_title else result.enriched_title,
            "summary": result.summary,
            "category": result.category,
            "author": content.author,
            "platform": content.platform,
        }

    if isinstance(last_err, groq.RateLimitError):
        raise EnrichmentRateLimitError(
            "AI summarization is temporarily busy. Please try again shortly.",
            detail=f"All Groq models rate-limited: {last_err}",
        ) from last_err

    raise EnrichmentOutputError(
        "Could not generate a summary for this post.",
        detail=f"All Groq models failed enrichment: {last_err}",
    ) from last_err
