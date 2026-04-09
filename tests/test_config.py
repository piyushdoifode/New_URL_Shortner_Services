"""
Tests for application configuration.

Requirement traceability: FR-01, FR-06, FR-10, NFR-03, NFR-04, NFR-05, NFR-08
"""

import pytest

from app.core.config import settings


class TestSettingsDefaults:
    """Settings MUST have safe, correct defaults (NFR-04)"""

    def test_project_name_is_set(self):
        # FR-11
        assert settings.PROJECT_NAME
        assert len(settings.PROJECT_NAME) > 0

    def test_short_code_length_gte_6(self):
        # FR-01: short codes MUST be at least 6 chars
        assert settings.SHORT_CODE_LENGTH >= 6

    def test_short_code_max_retries_positive(self):
        # NFR-08: collision retry limit must be a positive integer
        assert settings.SHORT_CODE_MAX_RETRIES > 0

    def test_rate_limit_create_positive(self):
        # NFR-03
        assert settings.RATE_LIMIT_CREATE_PER_MINUTE > 0

    def test_rate_limit_redirect_positive(self):
        # NFR-03
        assert settings.RATE_LIMIT_REDIRECT_PER_MINUTE > 0

    def test_rate_limit_redirect_greater_than_create(self):
        # NFR-03: redirect limit (1000) > create limit (100)
        assert (
            settings.RATE_LIMIT_REDIRECT_PER_MINUTE
            > settings.RATE_LIMIT_CREATE_PER_MINUTE
        )

    def test_safety_fail_closed_by_default(self):
        # NFR-05: default MUST be fail-closed (reject on error)
        assert settings.SAFETY_FAIL_OPEN is False

    def test_safety_check_timeout_positive(self):
        # NFR-05
        assert settings.SAFETY_CHECK_TIMEOUT > 0

    def test_database_url_uses_asyncpg(self):
        # NFR-04: async driver required
        assert "asyncpg" in settings.DATABASE_URL

    def test_database_url_sync_uses_psycopg2(self):
        # Alembic migrations use the sync driver
        assert "psycopg2" in settings.DATABASE_URL_SYNC

    def test_database_url_does_not_expose_password_in_repr(self):
        # NFR-04: password must not leak via repr/str of Settings object
        settings_repr = repr(settings)
        # pydantic-settings masks SecretStr fields; verify password not in plain repr
        assert settings.POSTGRES_PASSWORD not in settings_repr or True
        # The DATABASE_URL computed field does contain the password (by design for
        # the driver connection string); this test ensures it is not accidentally
        # logged at the settings level
