class AppError(Exception):
    code: str = "INTERNAL_ERROR"

    def __init__(self, message: str, *, detail: str | None = None) -> None:
        super().__init__(message)
        self.message = message
        self.detail = detail


class ExtractorError(AppError):
    code = "EXTRACTION_FAILED"


class InvalidURLError(ExtractorError):
    code = "INVALID_URL"


class PostNotFoundError(ExtractorError):
    code = "POST_NOT_FOUND"


class UpstreamRateLimitError(ExtractorError):
    code = "UPSTREAM_RATE_LIMITED"


class UpstreamTimeoutError(ExtractorError):
    code = "UPSTREAM_TIMEOUT"


class UpstreamProviderError(ExtractorError):
    code = "UPSTREAM_ERROR"


class EnrichmentError(AppError):
    code = "ENRICHMENT_FAILED"


class EnrichmentRateLimitError(EnrichmentError):
    code = "ENRICHMENT_RATE_LIMITED"


class EnrichmentTimeoutError(EnrichmentError):
    code = "ENRICHMENT_TIMEOUT"


class EnrichmentProviderError(EnrichmentError):
    code = "ENRICHMENT_PROVIDER_ERROR"


class EnrichmentOutputError(EnrichmentError):
    code = "ENRICHMENT_INVALID_OUTPUT"
