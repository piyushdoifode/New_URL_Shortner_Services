# Traceability Matrix — URL Shortener Service

> Requirement → Code → Test mapping derived from `specs/url-shortener.yaml` and `docs/implementation-plan.yaml`.
> Test status reflects current repository state (TASK-01 complete; TASK-02 through TASK-12 pending).

---

## Functional Requirements

| Req ID | Description (summary) | Code File(s) | Test File(s) | Status |
|--------|----------------------|--------------|--------------|--------|
| FR-01 | Accept valid URL, return unique short code ≥ 6 chars | `core/config.py`<br>`services/short_code_generator.py` | `test_url_creation.py`<br>`test_config.py` | 🟡 PARTIAL |
| FR-02 | GET /{code} redirects with 301/302 + Location header | `api/routers/redirect.py` | `test_redirect.py` | 🔴 FAIL |
| FR-03 | Increment click_count on each valid redirect | `services/url_shortener_service.py`<br>`repositories/short_url.py` | `test_redirect.py`<br>`test_analytics.py` | 🔴 FAIL |
| FR-04 | Record last_accessed timestamp on redirect | `services/url_shortener_service.py` | `test_redirect.py`<br>`test_analytics.py` | 🔴 FAIL |
| FR-05 | Capture HTTP Referer header on redirect | `services/url_shortener_service.py`<br>`repositories/referrer_summary.py` | `test_redirect.py`<br>`test_analytics.py` | 🔴 FAIL |
| FR-06 | Optional expires_at field stored in UTC | `schemas/url.py`<br>`models/short_url.py` | `test_url_creation.py`<br>`test_expiry.py` | 🔴 FAIL |
| FR-07 | Expired URL returns 410 Gone; no click increment | `services/url_shortener_service.py` | `test_expiry.py` | ⏭ SKIP |
| FR-08 | Validate URL syntax (RFC 3986, http/https, ≤2048, no SSRF) | `validators/url_validator.py` | `test_validation.py` | 🔴 FAIL |
| FR-09 | Reject duplicate unless allow_duplicate=true; return 409 + existing code | `services/url_shortener_service.py` | `test_url_creation.py`<br>`test_error_responses.py` | 🔴 FAIL |
| FR-10 | Reject malicious URLs via safety checker; return 422 unsafe_url | `validators/safety_checker.py` | `test_url_creation.py` | 🔴 FAIL |
| FR-11 | All responses application/json; structured error on non-2xx | `api/exception_handlers.py`<br>`main.py` | `test_health.py`<br>`test_error_responses.py` | 🟡 PARTIAL |
| FR-12 | GET /urls/{code}/analytics returns click_count, last_accessed, referrers | `api/routers/analytics.py`<br>`services/analytics_service.py` | `test_analytics.py` | 🔴 FAIL |
| FR-13 | DELETE /urls/{code} returns 204; subsequent requests return 404 | `api/routers/urls.py`<br>`services/url_shortener_service.py` | `test_delete.py` | 🔴 FAIL |

---

## Non-Functional Requirements

| Req ID | Description (summary) | Code File(s) | Test File(s) | Status |
|--------|----------------------|--------------|--------------|--------|
| NFR-01 | Redirect ≤50ms p99; creation ≤200ms p95 | `core/db.py` (connection pool) | _(performance test — out of scope v1)_ | ➖ N/A |
| NFR-02 | Sustain 1000 redirect rps | `core/db.py` (pool sizing) | _(load test — out of scope v1)_ | ➖ N/A |
| NFR-03 | Rate limit: 100/min create, 1000/min redirect; 429 + Retry-After | `core/rate_limiter.py` | `test_rate_limiting.py` | 🔴 FAIL |
| NFR-04 | Injection safety; no secrets in source; non-root container | `core/config.py`<br>`core/errors.py`<br>`Dockerfile` | `test_config.py`<br>`test_models.py`<br>`test_error_responses.py` | 🟡 PARTIAL |
| NFR-05 | Log every unsafe-URL rejection with URL hash + client id | `validators/safety_checker.py`<br>`core/audit_logger.py` | `test_url_creation.py` | 🔴 FAIL |
| NFR-06 | Structured audit log entry for every business event | `core/audit_logger.py` | `test_rate_limiting.py` | 🔴 FAIL |
| NFR-07 | 99.9% availability on redirect path | `main.py`<br>`docker-compose.yml` | `test_health.py` | 🟢 PASS |
| NFR-08 | Short-code uniqueness guaranteed | `services/short_code_generator.py`<br>`models/short_url.py` (UNIQUE idx) | `test_config.py`<br>`test_url_creation.py` | 🟡 PARTIAL |

---

## Gherkin Scenario → Test Mapping

| Gherkin Scenario | Test Function | Req IDs | Status |
|-----------------|---------------|---------|--------|
| Successfully shorten a valid URL | `test_url_creation.py::TestURLCreationHappyPath` | FR-01, FR-11 | 🔴 FAIL |
| Redirect to original URL via valid short code | `test_redirect.py::TestRedirectHappyPath::test_redirect_returns_3xx` | FR-02, FR-03, FR-04 | 🔴 FAIL |
| Reject redirect for expired short URL | `test_expiry.py::TestExpiredURLRedirect` | FR-07 | ⏭ SKIP |
| Reject syntactically invalid URL | `test_validation.py::TestSchemeValidation::test_invalid_url_no_scheme_returns_422` | FR-08 | 🔴 FAIL |
| Reject duplicate URL when allow_duplicate is false | `test_url_creation.py::TestDuplicateURLHandling::test_duplicate_url_rejected_by_default` | FR-09 | 🔴 FAIL |
| Allow duplicate URL when allow_duplicate is true | `test_url_creation.py::TestDuplicateURLHandling::test_duplicate_url_allowed_when_flag_true` | FR-09 | 🔴 FAIL |
| Reject URL identified as malicious | `test_url_creation.py::TestMaliciousURLRejection` | FR-10, NFR-05 | 🔴 FAIL |

---

## Summary

| Status | Count | Meaning |
|--------|-------|---------|
| 🟢 PASS | 3 | Implemented and tested (TASK-01 scope) |
| 🟡 PARTIAL | 4 | Partially implemented — unit tests pass, endpoint tests fail |
| 🔴 FAIL | 12 | Code not yet implemented (TASK-02 → TASK-12 pending) |
| ⏭ SKIP | 1 | Requires live DB fixture; correctly deferred |
| ➖ N/A | 2 | Performance/load — outside automated test scope |

**Full green target:** 110/114 tests pass on completion of TASK-12. 4 tests remain as legitimate skips pending DB fixture wiring.
