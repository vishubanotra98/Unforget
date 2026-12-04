import groq
from groq import AsyncGroq
from schemas.model import EnrichedResponse, ExtractionResponse
from pydantic import ValidationError
from dotenv import load_dotenv


from core.exceptions import (
    EnrichmentOutputError,
    EnrichmentProviderError,
    EnrichmentRateLimitError,
    EnrichmentTimeoutError,
)

load_dotenv()
client: AsyncGroq | None = None


def get_client() -> AsyncGroq:
    global client
    if client is None:
        client = AsyncGroq()
    return client

SYSTEM_PROMPT = (
    "You are an expert editor for a read-it-later app. Analyze the saved text post "
    "and populate the schema strictly from the provided content:\n"
    "- enriched_title: If the input Title is None or empty, generate a crisp, descriptive "
    "title (5-10 words) capturing the main subject—no clickbait or trailing periods. "
    "If a non-empty Title is already provided, you MUST return null.\n"
    "- tldr: One punchy sentence capturing the core takeaway.\n"
    "- summary: The best concise summary (2-5 sentences) preserving key facts, "
    "arguments, or steps. Write directly—never start with filler like 'This post discusses' "
    "or 'The author explains'. For very short posts, keep it brief without inventing details.\n"
    "- category: A short, consistent 1-2 word content category in Title Case "
    "(e.g., 'Software Engineering', 'AI & ML', 'Design', 'Startups', 'Finance', "
    "'Productivity', 'Science', 'Career', 'News', 'Culture'). Return null only if "
    "there is no clear topic."
)


# For Text
async def enricher_text(content: ExtractionResponse) -> EnrichedResponse:
    has_title = bool(content.title and content.title.strip())

    try:
        response = await get_client().chat.completions.create(
            model="openai/gpt-oss-20b",
            reasoning_effort="low",
            timeout=20.0,
            messages=[
                {
                    "role": "system",
                    "content": SYSTEM_PROMPT,
                },
                {
                    "role": "user",
                    "content": (
                        f"Title: {content.title if has_title else 'None'}\n"
                        f"Body: {content.body}\n"
                        f"Platform: {content.platform}\n"
                        f"Author: {content.author}"
                    ),
                },
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "enriched_text_response",
                    "strict": True,
                    "schema": EnrichedResponse.model_json_schema(),
                },
            },
        )

    except groq.APITimeoutError as exc:
        raise EnrichmentTimeoutError(
            "AI summarization took too long. Please try again.",
            detail=f"Groq timeout: {exc}",
        ) from exc

    except groq.RateLimitError as exc:
        raise EnrichmentRateLimitError(
            "AI summarization is temporarily busy. Please try again shortly.",
            detail=f"Groq 429: {exc}",
        ) from exc

    except groq.AuthenticationError as exc:
        raise EnrichmentProviderError(
            "AI summarization is temporarily unavailable.",
            detail=f"Groq auth failed (check GROQ_API_KEY): {exc}",
        ) from exc

    except groq.BadRequestError as exc:
        raise EnrichmentProviderError(
            "Could not process this post for summarization.",
            detail=f"Groq 400: {exc.body or exc}",
        ) from exc

    except (groq.APIStatusError, groq.APIConnectionError) as exc:
        raise EnrichmentProviderError(
            "AI summarization service is temporarily unavailable.",
            detail=f"Groq upstream failure: {exc}",
        ) from exc

    raw_content = response.choices[0].message.content

    if not raw_content:
        raise EnrichmentOutputError(
            "Could not generate a summary for this post.",
            detail="Groq returned an empty message content",
        )

    try:
        result = EnrichedResponse.model_validate_json(raw_content)

    except ValidationError as exc:
        raise EnrichmentOutputError(
            "Could not generate a summary for this post.",
            detail=f"LLM output failed schema validation: {exc}",
        ) from exc

    if has_title:
        result.enriched_title = None

    return result
