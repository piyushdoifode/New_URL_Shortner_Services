"""
Typed domain exception hierarchy.

Every exception maps 1-to-1 to an HTTP status code in exception_handlers.py.
Requirement traceability: FR-07, FR-08, FR-09, FR-10, FR-11, FR-13, NFR-03
"""


class URLShortenerError(Exception):
    """Base class for all domain exceptions."""


# ── 404 Not Found ──────────────────────────────────────────────────────────────
class NotFoundError(URLShortenerError):
    """Short code does not exist or has been deleted (FR-13)."""

    def __init__(self, code: str) -> None:
        self.code = code
        super().__init__(f"Short code '{code}' not found.")


# ── 409 Conflict ───────────────────────────────────────────────────────────────
class DuplicateURLError(URLShortenerError):
    """Original URL already exists and allow_duplicate=False (FR-09)."""

    def __init__(self, existing_short_code: str) -> None:
        self.existing_short_code = existing_short_code
        super().__init__(
            f"URL already exists with short code '{existing_short_code}'."
        )


# ── 410 Gone ───────────────────────────────────────────────────────────────────
class ExpiredURLError(URLShortenerError):
    """Short URL has passed its expiration date-time (FR-07)."""

    def __init__(self, code: str, expired_at: str) -> None:
        self.code = code
        self.expired_at = expired_at
        super().__init__(f"Short code '{code}' expired at {expired_at}.")


# ── 422 Unprocessable Entity ───────────────────────────────────────────────────
class InvalidURLError(URLShortenerError):
    """URL fails syntactic or SSRF validation (FR-08)."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(f"Invalid URL: {reason}")


class UnsafeURLError(URLShortenerError):
    """URL flagged as malicious by the safety checker (FR-10)."""

    def __init__(self) -> None:
        super().__init__("URL identified as unsafe and cannot be shortened.")


class InvalidExpiryError(URLShortenerError):
    """expires_at is present but invalid or in the past (FR-06)."""

    def __init__(self, reason: str) -> None:
        self.reason = reason
        super().__init__(f"Invalid expiry: {reason}")


# ── 429 Too Many Requests ──────────────────────────────────────────────────────
class RateLimitError(URLShortenerError):
    """Client has exceeded the per-minute rate limit (NFR-03)."""

    def __init__(self, retry_after: int) -> None:
        self.retry_after = retry_after
        super().__init__("Rate limit exceeded.")


# ── 503 Service Unavailable ────────────────────────────────────────────────────
class ShortCodeExhaustionError(URLShortenerError):
    """ShortCodeGenerator failed after MAX_RETRIES collisions (NFR-08)."""
