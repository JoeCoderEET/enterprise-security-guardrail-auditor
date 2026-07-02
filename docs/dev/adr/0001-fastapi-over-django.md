# ADR-0001: FastAPI over Django/Flask

**Status:** Accepted
**Date:** 2026-07-01

## Context

The Enterprise Security Guardrail Auditor requires a Python-based HTTP API layer that:

- Exposes a handful of CRUD-style endpoints for scan jobs and findings.
- Auto-generates interactive API documentation for developer and reviewer use.
- Integrates cleanly with Pydantic v2 models already used in the scanner layer.
- Starts quickly in CI and test environments; `TestClient` must support synchronous tests.
- Carries minimal framework overhead — there is no need for sessions, templates, or a built-in
  admin interface.

The candidates evaluated were **FastAPI 0.115**, **Django REST Framework 3.15**, and **Flask 3.x
with Flask-RESTX**.

## Decision

**FastAPI** was selected as the API framework.

### Evaluation Summary

| Criterion | FastAPI | Django REST Framework | Flask + Flask-RESTX |
|-----------|---------|----------------------|---------------------|
| Auto OpenAPI docs | Native (/docs, /redoc) | Third-party (drf-spectacular) | Partial (Swagger UI via extension) |
| Pydantic v2 integration | Native | Manual serializer mapping | Manual |
| Startup time | ~200 ms | ~1.5 s | ~300 ms |
| Async support | First-class | Limited | Third-party (Quart) |
| ORM bundled | No (SQLAlchemy added) | Yes (Django ORM) | No |
| Admin interface | No | Yes | No |
| Ecosystem maturity | Growing | Very mature | Very mature |

## Consequences

### Positive

- **Automatic OpenAPI/Swagger UI** at `/docs` and ReDoc at `/redoc` with zero configuration.
  Reviewers can exercise the API interactively without a separate tool.
- **Pydantic v2 native** — request bodies and response models are the same Pydantic classes used
  in the scanner layer. No separate serializer or DTO layer is needed.
- **Fast startup** — test suite cold-start is under 300 ms; iterative TDD cycles are unimpeded.
- **Type annotations enforced** — FastAPI validates path parameters, query parameters, and request
  bodies against Python type hints at runtime, catching contract violations early.
- **`TestClient` sync mode** — `starlette.testclient.TestClient` wraps the ASGI app in a
  synchronous interface, keeping test code simple and avoiding `pytest-asyncio` complexity.

### Negative

- **Smaller ecosystem** — Django's plugin library is significantly larger. Some capabilities
  (rate limiting, OAuth2 server, audit logging) require third-party packages or custom middleware.
- **No built-in admin interface** — Django admin provides a free CRUD UI over models. FastAPI
  offers no equivalent; the Streamlit dashboard fulfils this role for this project.
- **ORM not bundled** — SQLAlchemy 2.0 was added explicitly. This adds a dependency but also
  keeps the ORM layer decoupled from the framework.

### Upgrade Path

If the project scales to require async I/O (e.g., concurrent scan execution), FastAPI's
`async def` route handlers can be adopted incrementally without changing the framework.
If a PostgreSQL backend is needed, only `DATABASE_URL` in the environment changes; no ORM code
is touched (see ADR-0002).
