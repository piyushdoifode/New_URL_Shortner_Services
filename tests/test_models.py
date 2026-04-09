"""
Tests for domain exception hierarchy and error model correctness.

Requirement traceability: FR-07, FR-08, FR-09, FR-10, FR-11, FR-13, NFR-03
These tests exercise app/core/errors.py — available since TASK-01.
"""

import pytest

from app.core.errors import (
    DuplicateURLError,
    ExpiredURLError,
    InvalidExpiryError,
    InvalidURLError,
    NotFoundError,
    RateLimitError,
    ShortCodeExhaustionError,
    UnsafeURLError,
    URLShortenerError,
)


class TestExceptionHierarchy:
    """All domain exceptions MUST derive from URLShortenerError (FR-11)"""

    def test_not_found_is_domain_error(self):
        # FR-13
        assert issubclass(NotFoundError, URLShortenerError)

    def test_duplicate_url_is_domain_error(self):
        # FR-09
        assert issubclass(DuplicateURLError, URLShortenerError)

    def test_expired_url_is_domain_error(self):
        # FR-07
        assert issubclass(ExpiredURLError, URLShortenerError)

    def test_invalid_url_is_domain_error(self):
        # FR-08
        assert issubclass(InvalidURLError, URLShortenerError)

    def test_unsafe_url_is_domain_error(self):
        # FR-10
        assert issubclass(UnsafeURLError, URLShortenerError)

    def test_invalid_expiry_is_domain_error(self):
        # FR-06
        assert issubclass(InvalidExpiryError, URLShortenerError)

    def test_rate_limit_is_domain_error(self):
        # NFR-03
        assert issubclass(RateLimitError, URLShortenerError)

    def test_exhaustion_is_domain_error(self):
        # NFR-08
        assert issubclass(ShortCodeExhaustionError, URLShortenerError)


class TestExceptionAttributes:
    """Exceptions MUST carry the right attributes for error response building"""

    def test_not_found_carries_code(self):
        # FR-13, FR-11
        exc = NotFoundError("abc123")
        assert exc.code == "abc123"

    def test_duplicate_carries_existing_code(self):
        # FR-09, FR-11
        exc = DuplicateURLError("xyz789")
        assert exc.existing_short_code == "xyz789"

    def test_expired_carries_code_and_timestamp(self):
        # FR-07, FR-11
        exc = ExpiredURLError("exp001", "2000-01-01T00:00:00Z")
        assert exc.code == "exp001"
        assert exc.expired_at == "2000-01-01T00:00:00Z"

    def test_invalid_url_carries_reason(self):
        # FR-08, FR-11
        exc = InvalidURLError("missing scheme")
        assert exc.reason == "missing scheme"

    def test_rate_limit_carries_retry_after(self):
        # NFR-03, FR-11
        exc = RateLimitError(retry_after=45)
        assert exc.retry_after == 45

    def test_invalid_expiry_carries_reason(self):
        # FR-06
        exc = InvalidExpiryError("date is in the past")
        assert exc.reason == "date is in the past"


class TestExceptionMessages:
    """Exception str() should be non-empty (used as 'message' in error body)"""

    def test_not_found_has_message(self):
        assert len(str(NotFoundError("abc"))) > 0

    def test_duplicate_has_message(self):
        assert len(str(DuplicateURLError("abc"))) > 0

    def test_expired_has_message(self):
        assert len(str(ExpiredURLError("abc", "2000-01-01T00:00:00Z"))) > 0

    def test_invalid_url_has_message(self):
        assert len(str(InvalidURLError("bad scheme"))) > 0

    def test_unsafe_url_has_message(self):
        assert len(str(UnsafeURLError())) > 0

    def test_rate_limit_has_message(self):
        assert len(str(RateLimitError(60))) > 0
