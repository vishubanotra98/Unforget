import logging
from dotenv import load_dotenv

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from schemas.model import SaveRequest
from extractors.x import extract_x_data
from utils.router import extract_url

from core.exceptions import (
    AppError,
    EnrichmentError,
    EnrichmentProviderError,
    EnrichmentRateLimitError,
    EnrichmentTimeoutError,
    InvalidURLError,
    PostNotFoundError,
    UpstreamProviderError,
    UpstreamRateLimitError,
    UpstreamTimeoutError,
)

load_dotenv()

logger = logging.getLogger(__name__)

app = FastAPI()

ERROR_STATUS: dict[type[AppError], int] = {
    InvalidURLError: 400,
    PostNotFoundError: 404,
    UpstreamRateLimitError: 429,
    UpstreamTimeoutError: 504,
    UpstreamProviderError: 502,
}
ERROR_STATUS.update(
    {
        EnrichmentRateLimitError: 429,
        EnrichmentTimeoutError: 504,
        EnrichmentProviderError: 502,
    }
)


@app.exception_handler(AppError)
async def extractor_error_handler(request: Request, exc: AppError) -> JSONResponse:
    default_status = 502 if isinstance(exc, EnrichmentError) else 500
    status_code = ERROR_STATUS.get(type(exc), default_status)

    logger.warning(
        "Extractor failed [%s] on %s: %s",
        exc.code,
        request.url.path,
        exc.detail or exc.message,
    )

    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": exc.code, "message": exc.message}},
    )


@app.get("/health")
def health_check():
    return {"status": 200, "message": "Healthy"}


@app.post("/save")
async def save_post(payload: SaveRequest):
    url = payload.url
    resp = await extract_url(str(url))
    return resp
