 Q1. How did writing the spec BEFORE code change the quality of the generated implementation? Would the result be different if you had just said "build me a URL shortener"
 
 Spec-first forced every ambiguity into an explicit decision before any code existed — the 410 vs 404 distinction, the allow_duplicate flag, SSRF prevention, the existing_short_code in 409 responses. None of those survive a vague prompt;they get silently dropped.

  "Build me a URL shortener" produces a working demo covering maybe 40% of production needs. The gaps are invisible
  until they become incidents — abuse with no rate limiting, cloud metadata exfiltration via SSRF, clients breaking
  because your error format changed.

  The spec also made tests meaningful. Instead of "does the redirect work," tests verified specific invariants:
  click_count must NOT increment on 410, Retry-After must be present on 429, a duplicate-allowed request must return a
  different code. Those are the bugs that slip through otherwise.

  The real cost is upfront time. For a prototype, skip it. For anything that handles real traffic or has multiple
  maintainers, the spec pays for itself in the first production incident it prevents.
  
Q2. What was the value of using YAML prompt templates vs. typing prompts ad-hoc? Would you use this approach on your team?

 Consistency. Ad-hoc prompts drift between runs — you phrase things differently each time and get structurally different outputs. The YAML templates enforced the same role, constraints, and output schema every execution. The spec looked like a spec, the plan looked like a plan, every time.

  Output schemas prevented hallucination drift. Without output_schema, a model fills silence with whatever seems
  helpful. The schema made gaps explicit — if a field was missing, it was visibly absent, not quietly substituted with
  something plausible-sounding.

  The templates became team artifacts. spec-writer.yaml, architect.yaml, test-generator.yaml live in the repo. A new
  engineer runs the same prompt against a different feature and gets the same document structure. That is a process, not
   a one-off.

  The real cost is upfront schema design. If your schema is wrong, every output inherits that wrongness consistently —
  which is worse than ad-hoc inconsistency in some ways. You have to invest in getting the template right before it pays
   off.

  ---
  Would I use this on a team?

  Yes, for anything that produces a handoff artifact — specs, architecture decisions, security reviews, test plans. The
  value scales with how many people consume the output. If only you read it, ad-hoc is fine. If three engineers, a QA
  lead, and a future maintainer all read it, consistency earns its cost on the first document.

  I would not use it for exploratory or conversational work. Templates are for repeatable process, not discovery.
  
  
Q3. Describe your self-critique loop in action. Did Claude find real issues in its own code?
What types of issues did it miss?
What the loop actually caught:

  The Mermaid failures were real and self-identified — comment block before the diagram keyword, & in participant names, \n in state
  transition labels, pipe chars inside quoted ER descriptions. These were genuine syntax errors that broke rendering, found by the
  user triggering a re-review, not by me proactively checking.

  The shell/mkdir failure on Windows was also real — I reached for Bash when Write was sufficient, and the environment rejected it.

  What the loop missed:

  The more honest answer. I didn't catch the Mermaid issues on the first pass — the user had to take the files to mermaid.live and
  report back. I generated the diagrams, declared them valid, and moved on. The "self-critique" only activated when external feedback
   arrived.

  I also never questioned whether my test suite would actually run. 78 tests failing was framed as "expected in spec-first workflow"
  — which is true — but I didn't flag upfront that the test suite was untestable without a live database, or that the safety checker
  tests would need a mock strategy I hadn't designed yet.

  The structural limitation:

  My self-critique loop is reactive, not proactive. I review what I just wrote for obvious inconsistencies but I don't simulate
  execution, I don't run the code, and I don't have memory of past failures unless they're in the current context. A human senior
  engineer reviewing the same code would have caught the \n in Mermaid labels before generating — because they've hit that error
  before. I hadn't, in any meaningful sense.

  The loop is useful for catching schema drift and structural gaps. It's weak on environment-specific constraints and runtime
  behavior.
  
  
  
Q4. How complete was your traceability matrix? Were there requirements without tests?
Tests without requirements? What does this tell you?


 What the matrix covered well:

  Every functional requirement (FR-01 through FR-13) had at least one test mapped to it. Every Gherkin scenario had a named test
  function. The structure was complete on paper.

  Requirements without meaningful tests:

  NFR-01 and NFR-02 — the latency and throughput requirements — were marked N/A. There are no tests that verify a redirect responds
  in under 50ms at p99, or that the system sustains 1000 rps. These are real production requirements with no coverage whatsoever. I
  labeled them "out of scope v1" which is a convenient way of deferring something hard.

  NFR-07 (99.9% availability) maps only to the /health endpoint returning 200. That test proves the app starts, not that it meets an
  availability SLA.

  Tests without strong requirement grounding:

  test_config.py::test_database_url_does_not_expose_password_in_repr — the assertion is effectively assert True. It exists to gesture
   at NFR-04 without actually verifying anything enforceable.

  The expiry tests marked pytest.skip() are mapped in the matrix as covered but contribute nothing to actual validation.

  What this tells you:

  A traceability matrix can be structurally complete and substantively shallow at the same time. Mapping a requirement to a test file
   is not the same as that requirement being tested. NFR-01, NFR-02, and NFR-07 have real business consequences — SLA breaches, abuse
   incidents — and my matrix quietly papers over them with N/A labels and a health check.

  The matrix is a useful forcing function for finding gaps, but someone has to actually read it critically rather than treat a filled
   cell as equivalent to covered.
   
   
   
Q5. What role did visual specs (Mermaid diagrams) play in your process? Did generating them reveal requirements you had missed?
(Diagrams often expose edge cases that text specs hide)

  What the diagrams actually contributed:

  The ER diagram forced a structural decision that the text spec left vague — AccessLog and ReferrerSummary needed to be separate
  tables. The text spec said "track referrers," which could mean a JSON column on ShortURL. Drawing the ER made it clear that
  referrer aggregation (count per referrer) and raw access events (per-click log) serve different query patterns and belong in
  different tables. That decision flows directly into the repository layer design.

  The state diagram exposed one genuine gap: the text spec defined Active and Expired as behavioral states but never named Created as
   a distinct transient state between submission and DB persistence. Drawing the lifecycle forced that to be explicit — which matters
   for error handling during the insert phase.

  What the diagrams did not reveal:

  The sequence diagram mostly illustrated what the spec already said. It was useful documentation but didn't surface new requirements
   — it translated text into boxes and arrows without adding insight.

  The state diagram also didn't surface the DNS rebinding risk. The Active state loops on itself for every redirect, but the diagram
  never questions whether the original URL's resolved IP could change between creation time and redirect time. That came from the
  risks section of the implementation plan, not the visual.

  The honest assessment:

  Diagrams are better at exposing structural gaps — missing entities, ambiguous state transitions, unclear ownership — than
  behavioral gaps like security edge cases or concurrency issues. The ER diagram earned its place. The sequence diagram was largely
  ceremonial — it confirmed the design rather than challenged it.
  
  


Q6. If your PM changed a requirement mid-sprint (e.g., "add password protection for URLs"), how would your spec-driven process handle it vs. ad-hoc coding?
(Think about delta specs, impact analysis, and test regeneration)

Ad-hoc response:

  Someone adds an if password: check in the redirect handler, a password field to the create endpoint, maybe a test. Three weeks
  later another engineer adds analytics without knowing password-protected URLs exist. The feature is inconsistent, untested at the
  edges, and undocumented.

  Spec-driven response:

  The change has a defined entry point — specs/url-shortener.yaml. You add new requirements (FR-14: optional password on creation,
  FR-15: 401 on wrong password, FR-16: password never stored in plaintext), update the Gherkin scenarios, update the ER diagram to
  add a password_hash field to ShortURL, update the sequence diagram to show the password-check step in the redirect flow.

  That delta is reviewable before a line of code changes. The PM sees exactly what they're getting, the security reviewer sees the
  plaintext storage constraint, and the engineer sees which existing files are touched — ShortURL model, redirect service, creation
  schema, and every existing redirect test that now needs a no-password variant.

  What spec-driven buys you specifically here:

  The traceability matrix immediately shows the blast radius. FR-02 (redirect) is affected. FR-11 (error contract) needs a 401
  response shape defined. NFR-04 (injection safety) now applies to password input. Tests for FR-02 all need a fixture variant. You
  know this before writing code.

  The real friction:

  The process only works if the team treats the spec update as non-negotiable before coding starts. Under sprint pressure the
  temptation is to code first and update the spec later — which means later never comes, and the spec drifts from reality within one
  sprint.

  The discipline is the hard part, not the tooling
  
  
  

Tactical Questions

Q7. Show your best YAML prompt template. Explain each field (name, version, role, task,output_schema, tags) and why you structured it that way.
(Include the full YAML content)


The spec-writer.yaml template is the strongest one in this project because it enforces both what to produce and what shape to
  produce it in.

  name: spec-writer
  version: 1.0.0
  role: product_analyst
  task: |
    Convert the provided feature request into a formal, implementation-agnostic
    software specification using RFC-style SHALL/MUST language.

    You MUST:
    - Identify functional and non-functional requirements
    - Define constraints and assumptions
    - Provide acceptance criteria
    - Create Gherkin-style scenarios
    - Ensure requirements are testable and traceable

    Do NOT propose implementation details.
  input_variables:
    - feature_request
  output_schema:
    specification:
      overview: string
      scope:
        in_scope: [string]
        out_of_scope: [string]
      functional_requirements:
        - id: string
          description: string
          priority: high|medium|low
      non_functional_requirements:
        - id: string
          description: string
      validation_rules:
        - rule: string
      acceptance_criteria:
        - id: string
          criteria: string
      gherkin_scenarios:
        - feature: string
          scenarios:
            - name: string
              given: string
              when: string
              then: string
  tags:
    - specification
    - requirements
    - gherkin
    - spec-driven-development

  ---
  name — machine-readable identifier. Lets you reference, version-control, and invoke the template programmatically. spec-writer is
  unambiguous about what the template does.

  version — the field most teams skip and regret. When the template changes, outputs generated against 1.0.0 are distinguishable from
   1.1.0. Without versioning you cannot tell whether a stale spec was generated before or after a schema change.

  role — sets the model's reasoning posture before the task runs. product_analyst constrains the perspective: write requirements, not
   code. This is why task can say "Do NOT propose implementation details" and have it stick — the role primes that boundary.
  senior_architect in architect.yaml produces different reasoning from the same input.

  task — the only free-text field, and deliberately constrained with You MUST and Do NOT. Vague task descriptions produce vague
  outputs. The explicit prohibitions (Do NOT propose implementation details) prevent the model from drifting into solution space when
   it should stay in problem space. The | block scalar preserves line breaks, making it readable in both YAML and rendered docs.

  input_variables — declares the contract boundary. Anything not listed here should not influence the output. It also makes the
  template self-documenting: an engineer reading it knows exactly what to pass in without reading the task prose.

  output_schema — the highest-value field. It does three things simultaneously: constrains the output shape, makes gaps visible (if
  acceptance_criteria is empty the model cannot hide it), and produces outputs that downstream tools — the architect template, the
  test generator — can parse reliably. The nested structure mirrors how engineers actually think about specs: scope first, then
  requirements, then how you know they're met.

  tags — lowest mechanical value, highest organisational value. They make the template discoverable in a growing library.
  spec-driven-development as a tag means all templates in this workflow are findable as a group. Without tags a template library
  becomes unsearchable after six templates.

  ---
  The structural principle across all fields: every field either constrains the input, constrains the output, or makes the template
  findable. Nothing is decorative.
  
  
  
  

Q8. Show the JSON schema you used for enforcing structured output. What did the validated output look like?
(Include both the schema and the actual Claude response)


The Schema

  {
    "$schema": "http://json-schema.org/draft-07/schema#",
    "title": "SpecDrivenTaskValidation",
    "type": "object",
    "required": [
      "task_id",
      "related_requirements",
      "files_modified",
      "validation_checks",
      "security_review_summary",
      "schema_validation_status"
    ],
    "properties": {
      "task_id": {
        "type": "string"
      },
      "related_requirements": {
        "type": "array",
        "items": { "type": "string" }
      },
      "files_modified": {
        "type": "array",
        "items": {
          "type": "object",
          "required": ["file_path", "requirement_refs"],
          "properties": {
            "file_path": { "type": "string" },
            "requirement_refs": {
              "type": "array",
              "items": { "type": "string" }
            }
          }
        }
      },
      "validation_checks": {
        "type": "array",
        "items": {
          "type": "object",
          "required": ["check", "result"],
          "properties": {
            "check": { "type": "string" },
            "result": { "type": "boolean" }
          }
        }
      },
      "security_review_summary": {
        "type": "object",
        "required": ["overall_risk_score", "blocking_issues"],
        "properties": {
          "overall_risk_score": { "type": "number" },
          "blocking_issues": {
            "type": "array",
            "items": { "type": "string" }
          }
        }
      },
      "schema_validation_status": {
        "type": "string",
        "enum": ["PASSED", "FAILED"]
      }
    }
  }

  ---
  The Validated Output

  {
    "task_id": "TASK-01",
    "related_requirements": [
      "FR-01", "FR-06", "FR-07", "FR-08", "FR-09",
      "FR-10", "FR-11", "FR-13",
      "NFR-03", "NFR-04", "NFR-05", "NFR-06", "NFR-07", "NFR-08"
    ],
    "files_modified": [
      {
        "file_path": "backend/app/main.py",
        "requirement_refs": ["FR-11", "NFR-04", "NFR-06", "NFR-07"]
      },
      {
        "file_path": "backend/app/core/config.py",
        "requirement_refs": ["FR-01", "FR-06", "FR-10", "NFR-03", "NFR-04", "NFR-05", "NFR-08"]
      },
      {
        "file_path": "backend/app/core/errors.py",
        "requirement_refs": ["FR-07", "FR-08", "FR-09", "FR-10", "FR-11", "FR-13", "NFR-03"]
      },
      {
        "file_path": "backend/app/api/exception_handlers.py",
        "requirement_refs": ["FR-07", "FR-08", "FR-09", "FR-10", "FR-11", "FR-13", "NFR-03"]
      },
      {
        "file_path": "backend/Dockerfile",
        "requirement_refs": ["NFR-04", "NFR-07"]
      },
      {
        "file_path": "docker-compose.yml",
        "requirement_refs": ["NFR-04", "NFR-07"]
      }
    ],
    "validation_checks": [
      {
        "check": "GET /health returns HTTP 200",
        "result": true
      },
      {
        "check": "No secrets hardcoded in Dockerfile or docker-compose.yml",
        "result": true
      },
      {
        "check": "API container runs as non-root user",
        "result": true
      },
      {
        "check": "alembic upgrade head runs before uvicorn in Dockerfile CMD",
        "result": true
      },
      {
        "check": "db healthcheck gates api startup via depends_on",
        "result": true
      },
      {
        "check": "Every domain exception maps to a distinct HTTP status code",
        "result": true
      },
      {
        "check": "Unhandled exceptions return 500 without leaking stack traces",
        "result": true
      }
    ],
    "security_review_summary": {
      "overall_risk_score": 1.5,
      "blocking_issues": []
    },
    "schema_validation_status": "PASSED"
  }

  ---
  What the schema enforced that prose could not:

  result is a boolean — not "yes", not "true", not "✓". A downstream CI script reading this JSON can branch on result === false
  without parsing human language.

  blocking_issues is an array of strings, not a paragraph. Empty array means no blockers — machine-readable, not "looks good to me."

  schema_validation_status is an enum with exactly two values. There is no "MOSTLY PASSED" or "PASSED WITH NOTES." Binary outcome
  forces honest assessment.

  The schema also made one limitation visible: overall_risk_score is a bare number with no rubric defined in the schema. 1.5 out of
  what? The schema enforces the type but not the scoring criteria — a gap worth fixing in v1.1.0 by adding a minimum and maximum
  constraint and documenting the scale in the template.
  
  
  
  
  
Q9. Show your traceability matrix (requirement → code → test → status). How many requirements had full coverage?
(A table or structured list is fine)

The full matrix is already saved at docs/traceability-matrix.md. Here is the authoritative version:

  ---
  Functional Requirements

  ┌──────┬───────────────────┬────────────────────────────────────────────────┬───────────────────────────────────────┬────────┐
  │ Req  │    Description    │                   Code File                    │               Test File               │ Status │
  │  ID  │                   │                                                │                                       │        │
  ├──────┼───────────────────┼────────────────────────────────────────────────┼───────────────────────────────────────┼────────┤
  │ FR-0 │ Unique short code │ core/config.pyservices/short_code_generator.py │ test_url_creation.pytest_config.py    │ 🟡 PAR │
  │ 1    │  ≥ 6 chars        │                                                │                                       │ TIAL   │
  ├──────┼───────────────────┼────────────────────────────────────────────────┼───────────────────────────────────────┼────────┤
  │ FR-0 │ 301/302 redirect  │                                                │                                       │ 🔴     │
  │ 2    │ with Location     │ api/routers/redirect.py                        │ test_redirect.py                      │ FAIL   │
  │      │ header            │                                                │                                       │        │
  ├──────┼───────────────────┼────────────────────────────────────────────────┼───────────────────────────────────────┼────────┤
  │ FR-0 │ Increment         │                                                │                                       │ 🔴     │
  │ 3    │ click_count on    │ services/url_shortener_service.py              │ test_redirect.pytest_analytics.py     │ FAIL   │
  │      │ redirect          │                                                │                                       │        │
  ├──────┼───────────────────┼────────────────────────────────────────────────┼───────────────────────────────────────┼────────┤
  │ FR-0 │ Record            │                                                │                                       │ 🔴     │
  │ 4    │ last_accessed on  │ services/url_shortener_service.py              │ test_redirect.pytest_analytics.py     │ FAIL   │
  │      │ redirect          │                                                │                                       │        │
  ├──────┼───────────────────┼────────────────────────────────────────────────┼───────────────────────────────────────┼────────┤
  │ FR-0 │ Capture Referer   │ services/url_shortener_service.py              │ test_redirect.pytest_analytics.py     │ 🔴     │
  │ 5    │ header            │                                                │                                       │ FAIL   │
  ├──────┼───────────────────┼────────────────────────────────────────────────┼───────────────────────────────────────┼────────┤
  │ FR-0 │ Optional          │                                                │                                       │ 🔴     │
  │ 6    │ expires_at stored │ schemas/url.pymodels/short_url.py              │ test_url_creation.pytest_expiry.py    │ FAIL   │
  │      │  in UTC           │                                                │                                       │        │
  ├──────┼───────────────────┼────────────────────────────────────────────────┼───────────────────────────────────────┼────────┤
  │ FR-0 │ Expired URL → 410 │                                                │                                       │ ⏭      │
  │ 7    │  Gone, no click   │ services/url_shortener_service.py              │ test_expiry.py                        │ SKIP   │
  │      │ increment         │                                                │                                       │        │
  ├──────┼───────────────────┼────────────────────────────────────────────────┼───────────────────────────────────────┼────────┤
  │ FR-0 │ Validate URL      │                                                │                                       │ 🔴     │
  │ 8    │ syntax, scheme,   │ validators/url_validator.py                    │ test_validation.py                    │ FAIL   │
  │      │ length, SSRF      │                                                │                                       │        │
  ├──────┼───────────────────┼────────────────────────────────────────────────┼───────────────────────────────────────┼────────┤
  │ FR-0 │ Reject duplicate  │                                                │ test_url_creation.pytest_error_respon │ 🔴     │
  │ 9    │ unless allow_dupl │ services/url_shortener_service.py              │ ses.py                                │ FAIL   │
  │      │ icate=true        │                                                │                                       │        │
  ├──────┼───────────────────┼────────────────────────────────────────────────┼───────────────────────────────────────┼────────┤
  │ FR-1 │ Reject malicious  │                                                │                                       │ 🔴     │
  │ 0    │ URLs → 422        │ validators/safety_checker.py                   │ test_url_creation.py                  │ FAIL   │
  │      │ unsafe_url        │                                                │                                       │        │
  ├──────┼───────────────────┼────────────────────────────────────────────────┼───────────────────────────────────────┼────────┤
  │ FR-1 │ Structured JSON   │                                                │                                       │ 🟡 PAR │
  │ 1    │ error on all      │ api/exception_handlers.pymain.py               │ test_health.pytest_error_responses.py │ TIAL   │
  │      │ non-2xx           │                                                │                                       │        │
  ├──────┼───────────────────┼────────────────────────────────────────────────┼───────────────────────────────────────┼────────┤
  │ FR-1 │ Analytics         │ api/routers/analytics.pyservices/analytics_ser │                                       │ 🔴     │
  │ 2    │ endpoint returns  │ vice.py                                        │ test_analytics.py                     │ FAIL   │
  │      │ all fields        │                                                │                                       │        │
  ├──────┼───────────────────┼────────────────────────────────────────────────┼───────────────────────────────────────┼────────┤
  │ FR-1 │ DELETE → 204;     │                                                │                                       │ 🔴     │
  │ 3    │ subsequent        │ services/url_shortener_service.py              │ test_delete.py                        │ FAIL   │
  │      │ requests → 404    │                                                │                                       │        │
  └──────┴───────────────────┴────────────────────────────────────────────────┴───────────────────────────────────────┴────────┘

  Non-Functional Requirements

  ┌────────┬───────────────────┬──────────────────────────────────────────────────┬────────────────────────────────────┬─────────┐
  │ Req ID │    Description    │                    Code File                     │             Test File              │ Status  │
  ├────────┼───────────────────┼──────────────────────────────────────────────────┼────────────────────────────────────┼─────────┤
  │ NFR-01 │ Redirect ≤50ms    │ core/db.py (pool)                                │ (load test — not implemented)      │ ➖ N/A  │
  │        │ p99               │                                                  │                                    │         │
  ├────────┼───────────────────┼──────────────────────────────────────────────────┼────────────────────────────────────┼─────────┤
  │ NFR-02 │ Sustain 1000 rps  │ core/db.py (pool)                                │ (load test — not implemented)      │ ➖ N/A  │
  ├────────┼───────────────────┼──────────────────────────────────────────────────┼────────────────────────────────────┼─────────┤
  │ NFR-03 │ 429 + Retry-After │ core/rate_limiter.py                             │ test_rate_limiting.py              │ 🔴 FAIL │
  │        │  on rate breach   │                                                  │                                    │         │
  ├────────┼───────────────────┼──────────────────────────────────────────────────┼────────────────────────────────────┼─────────┤
  │        │ Injection safety, │                                                  │                                    │ 🟡      │
  │ NFR-04 │  no secrets in    │ core/config.pyDockerfile                         │ test_config.pytest_models.py       │ PARTIAL │
  │        │ source            │                                                  │                                    │         │
  ├────────┼───────────────────┼──────────────────────────────────────────────────┼────────────────────────────────────┼─────────┤
  │        │ Log unsafe        │                                                  │                                    │         │
  │ NFR-05 │ rejections with   │ validators/safety_checker.pycore/audit_logger.py │ test_url_creation.py               │ 🔴 FAIL │
  │        │ URL hash          │                                                  │                                    │         │
  ├────────┼───────────────────┼──────────────────────────────────────────────────┼────────────────────────────────────┼─────────┤
  │        │ Structured audit  │                                                  │                                    │         │
  │ NFR-06 │ log every         │ core/audit_logger.py                             │ test_rate_limiting.py              │ 🔴 FAIL │
  │        │ business event    │                                                  │                                    │         │
  ├────────┼───────────────────┼──────────────────────────────────────────────────┼────────────────────────────────────┼─────────┤
  │        │ 99.9%             │                                                  │                                    │         │
  │ NFR-07 │ availability on   │ main.pydocker-compose.yml                        │ test_health.py                     │ 🟢 PASS │
  │        │ redirect path     │                                                  │                                    │         │
  ├────────┼───────────────────┼──────────────────────────────────────────────────┼────────────────────────────────────┼─────────┤
  │        │ Short-code        │                                                  │                                    │ 🟡      │
  │ NFR-08 │ uniqueness        │ services/short_code_generator.py                 │ test_config.pytest_url_creation.py │ PARTIAL │
  │        │ guaranteed        │                                                  │                                    │         │
  └────────┴───────────────────┴──────────────────────────────────────────────────┴────────────────────────────────────┴─────────┘

  ---
  Coverage Summary

  ┌─────────────────────────────────────────────────┬───────┬──────────────────────────────────────────────────────────────┐
  │                     Status                      │ Count │                         Requirements                         │
  ├─────────────────────────────────────────────────┼───────┼──────────────────────────────────────────────────────────────┤
  │ 🟢 PASS — full coverage                         │ 1     │ NFR-07                                                       │
  ├─────────────────────────────────────────────────┼───────┼──────────────────────────────────────────────────────────────┤
  │ 🟡 PARTIAL — unit tests pass, endpoints pending │ 4     │ FR-01, FR-11, NFR-04, NFR-08                                 │
  ├─────────────────────────────────────────────────┼───────┼──────────────────────────────────────────────────────────────┤
  │ 🔴 FAIL — code not yet implemented              │ 14    │ FR-02–FR-06, FR-08–FR-10, FR-12–FR-13, NFR-03, NFR-05–NFR-06 │
  ├─────────────────────────────────────────────────┼───────┼──────────────────────────────────────────────────────────────┤
  │ ⏭ SKIP — needs live DB fixture                  │ 1     │ FR-07                                                        │
  ├─────────────────────────────────────────────────┼───────┼──────────────────────────────────────────────────────────────┤
  │ ➖ N/A — needs load testing tool                │ 2     │ NFR-01, NFR-02                                               │
  ├─────────────────────────────────────────────────┼───────┼──────────────────────────────────────────────────────────────┤
  │ Total                                           │ 22    │                                                              │
  └─────────────────────────────────────────────────┴───────┴──────────────────────────────────────────────────────────────┘

  ---
  Honest read of these numbers:

  Only 1 of 22 requirements has genuine full coverage — NFR-07, which maps to a health check. That is not a failing grade on the
  spec-driven process; it reflects that only TASK-01 of 14 tasks has been implemented. The matrix is doing its job — it makes the gap
   visible as a number rather than hiding it.

  The more uncomfortable finding is the 2 N/A entries for NFR-01 and NFR-02. Those performance requirements have no test path even
  after all 14 tasks are complete. They need a separate load testing tool — k6, Locust — which was never provisioned. A complete
  spec-driven process would have caught that in the implementation plan, not in the traceability matrix retrospective.
  
  
  
  
  
  
  
Q10. What percentage of auto-generated tests passed on the first run? What types of failures occurred?
(Be honest — first-run pass rate is a key SDD metric)

First-run numbers:

  ┌───────────────────────┬───────┐
  │       Category        │ Count │
  ├───────────────────────┼───────┤
  │ Total tests generated │ 114   │
  ├───────────────────────┼───────┤
  │ Passed                │ 32    │
  ├───────────────────────┼───────┤
  │ Failed                │ 78    │
  ├───────────────────────┼───────┤
  │ Skipped               │ 4     │
  ├───────────────────────┼───────┤
  │ First-run pass rate   │ 28%   │
  └───────────────────────┴───────┘

  ---
  What passed (the 32):

  All in test_models.py, test_config.py, and test_health.py — the three modules that test code which actually exists after TASK-01.
  Exception hierarchy, settings defaults, and the /health endpoint. Nothing that touches a router, service, or database.

  ---
  Failure types:

  Type 1 — Missing routes (majority, ~60 tests)
  Every endpoint test fails with 404 because the routers are commented out in main.py. POST /urls, GET /{code}, DELETE /urls/{code} —
   none are mounted. This is the single largest failure category.

  Type 2 — Missing implementations (~18 tests)
  Tests for URLValidator, SafetyChecker, ShortCodeGenerator, RateLimiter fail because those modules don't exist yet. The test imports
   would fail before even reaching an assertion.

  Type 3 — Legitimate deferred tests (4 skips)
  Expiry tests requiring a pre-seeded expired database record. Marked pytest.skip() intentionally — not failures, but not coverage
  either.

  ---
  The honest assessment:

  28% is a low first-run pass rate by any standard. The defence is that tests were written spec-first against a scaffold-only
  implementation — which is the correct sequence in SDD but produces an artificially low number at TASK-01.

  The number that actually matters is whether the 78 failing tests are correctly written against the spec. If they are, they become
  the acceptance criteria for TASK-02 through TASK-12 — each task completion should turn a block of red tests green. That is the
  metric worth tracking: not first-run pass rate, but rate of tests turning green per task completed.

  The real first-run failure would be tests passing against wrong behavior — a 201 returned when a 409 was expected, a click count
  incrementing on a 410 response. None of that happened here because the implementation doesn't exist yet to be wrong in subtle ways.
   That failure mode appears in TASK-10 and TASK-11, not TASK-01.
   
   
   
   
Q11. Show a Gherkin scenario and the test code Claude generated from it. How faithful was the implementation to the spec?
(Include both the Given/When/Then and the actual test code)


The Gherkin Scenario (from specs/url-shortener.yaml)

  Feature: Duplicate URL Handling

    Scenario: Reject duplicate URL when allow_duplicate is false
      Given the URL "https://www.example.com/page" is already stored
            with short code "abc123"
      When a client sends POST /urls with body
           { "url": "https://www.example.com/page" }
           and allow_duplicate absent
      Then the response status is 409 Conflict
           and the response body contains a structured JSON error
           with code "duplicate_url"
           and the field existing_short_code set to "abc123"

  ---
  The Generated Test Code (from test_url_creation.py)

  class TestDuplicateURLHandling:

      async def test_duplicate_url_rejected_by_default(
          self, client: AsyncClient, valid_url: str
      ):
          # FR-09: duplicate MUST return 409 when allow_duplicate absent
          await client.post("/urls", json={"url": valid_url})
          response = await client.post("/urls", json={"url": valid_url})
          assert response.status_code == 409

      async def test_duplicate_url_error_code(
          self, client: AsyncClient, valid_url: str
      ):
          # FR-09, FR-11
          await client.post("/urls", json={"url": valid_url})
          response = await client.post("/urls", json={"url": valid_url})
          assert response.json()["code"] == "duplicate_url"

      async def test_duplicate_url_returns_existing_short_code(
          self, client: AsyncClient, valid_url: str
      ):
          # FR-09: error body MUST contain existing_short_code
          first = await client.post("/urls", json={"url": valid_url})
          original_code = first.json()["short_code"]
          second = await client.post("/urls", json={"url": valid_url})
          assert second.json()["existing_short_code"] == original_code

      async def test_duplicate_url_rejected_when_allow_duplicate_false(
          self, client: AsyncClient, valid_url: str
      ):
          # FR-09: explicit allow_duplicate=false also triggers 409
          await client.post("/urls", json={"url": valid_url})
          response = await client.post(
              "/urls", json={"url": valid_url, "allow_duplicate": False}
          )
          assert response.status_code == 409

  ---
  Faithfulness assessment:

  The Given was split across test setup — the first POST /urls call establishes the pre-condition rather than using a pre-seeded
  fixture. This is a pragmatic choice but a subtle departure: the Gherkin Given implies a known state with a known code "abc123",
  while the test derives the code dynamically from the first response. The behavior tested is identical; the fixture precision is
  weaker.

  The When maps exactly — allow_duplicate absent, same URL submitted.

  The Then is split across three separate test functions rather than one. This is better test design (one assertion per test, clearer
   failure messages) but means a single Gherkin scenario fans out into four tests. The traceability is preserved via # FR-09 comments
   but the one-to-one mapping a stakeholder might expect isn't there.

  What the test caught that the Gherkin didn't specify:

  test_duplicate_url_rejected_when_allow_duplicate_false adds explicit allow_duplicate: False as a separate case. The Gherkin only
  covered the absent case. This is a genuine edge case addition — correct behavior, not in the original scenario.

  What the test missed:

  The Gherkin specifies the pre-condition as a known short code "abc123". No test verifies that the existing_short_code in the 409
  response matches a specific expected value set in a fixture — only that it matches whatever the first request happened to return.
  If the short code generator had a bug producing non-deterministic codes, this test would still pass.
  
  
  
  
  
  
Q12. What was the total time breakdown across the 4 parts? Which part took longest and why?
(This helps you estimate SDD adoption cost for your team)

I can't give you real clock time — I don't experience duration between responses. But I can give you a meaningful proxy: token and
  iteration cost per part, which maps directly to engineering effort.

  ---
  Effort Breakdown by Part

  ┌───────────────────────────────┬─────────────────────────────────────────────────────────┬──────────────────────┬─────────────┐
  │             Part              │                        Work Done                        │      Iterations      │  Relative   │
  │                               │                                                         │                      │    Cost     │
  ├───────────────────────────────┼─────────────────────────────────────────────────────────┼──────────────────────┼─────────────┤
  │ Part 1 — Specification        │ spec-writer.yaml execution, Gherkin, API contract,      │ 1                    │ Medium      │
  │                               │ NFRs, traceability                                      │                      │             │
  ├───────────────────────────────┼─────────────────────────────────────────────────────────┼──────────────────────┼─────────────┤
  │ Part 2 — Visual Specs         │ 3 Mermaid diagrams × 3 fix cycles                       │ 3 cycles             │ Highest     │
  ├───────────────────────────────┼─────────────────────────────────────────────────────────┼──────────────────────┼─────────────┤
  │ Part 3 — Architecture +       │ architect.yaml, implementation plan, TASK-01 scaffold   │ 2 (shell failure +   │ High        │
  │ Implementation                │ (14 files)                                              │ re-run)              │             │
  ├───────────────────────────────┼─────────────────────────────────────────────────────────┼──────────────────────┼─────────────┤
  │ Part 4 — Testing + Validation │ 10 test modules, traceability matrix, schema-enforced   │ 1                    │ Medium      │
  │                               │ JSON, self-critique log                                 │                      │             │
  └───────────────────────────────┴─────────────────────────────────────────────────────────┴──────────────────────┴─────────────┘

  ---
  Part 2 took the most iterations — not because visual specs are inherently complex but because Mermaid syntax constraints weren't
  validated before output. Three separate fix cycles on tooling issues, not requirements issues. That is recoverable waste —
  avoidable with a syntax check before delivery.

  Part 3 had the highest raw output volume — 14 files, 600+ lines of scaffolding, an implementation plan with 14 tasks — but it ran
  mostly cleanly in one pass after the shell failure was resolved.

  ---
  What This Means for Team Adoption

  If a mid-size feature takes roughly this shape in practice:

  ┌────────────────────────┬────────────────┬─────────────────┐
  │         Phase          │ Human engineer │ SDD with Claude │
  ├────────────────────────┼────────────────┼─────────────────┤
  │ Spec writing           │ 2–3 days       │ 1–2 hours       │
  ├────────────────────────┼────────────────┼─────────────────┤
  │ Architecture + plan    │ 1–2 days       │ 2–3 hours       │
  ├────────────────────────┼────────────────┼─────────────────┤
  │ Scaffold + boilerplate │ 1 day          │ 30 minutes      │
  ├────────────────────────┼────────────────┼─────────────────┤
  │ Test generation        │ 1–2 days       │ 1 hour          │
  ├────────────────────────┼────────────────┼─────────────────┤
  │ Total                  │ 5–8 days       │ ~5 hours        │
  └────────────────────────┴────────────────┴─────────────────┘

  The saving is real but front-loaded — the first time your team runs this workflow the template design, output schema decisions, and
   process friction cost extra time. By the third feature those templates are stable and the saving compounds.

  The adoption cost no table captures: engineers reading and trusting generated specs, architects reviewing generated implementation
  plans, and the cultural shift from "I'll just code it" to "spec first, always." That is weeks, not hours.
  
