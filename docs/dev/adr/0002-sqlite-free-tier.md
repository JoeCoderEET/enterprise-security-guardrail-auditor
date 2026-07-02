# ADR-0002: SQLite as Free-Tier Database

**Status:** Accepted
**Date:** 2026-07-01

## Context

The challenge specification requires a **free-tier** database. The tool is single-user,
single-node, and intended for use by individual engineers or small DevOps teams scanning
Terraform files as part of a CI pipeline or local review process.

Candidates evaluated:

- **SQLite** — file-based, no server process, bundled with Python.
- **PostgreSQL (free tier via Render / Railway)** — full relational DB, requires external service.
- **TinyDB** — pure-Python document store, no SQL, no migrations.

Key constraints that shaped the decision:

1. Zero external services — the tool must work in an air-gapped or restricted network.
2. Portability — a developer must be able to clone the repo, run `make dev`, and have a working
   database with no additional setup steps.
3. Data volume — scan history for a single team fits well within single-digit MB; no concurrent
   multi-process writes are expected.

## Decision

**SQLite** backed by **SQLAlchemy 2.0 ORM**.

The database file is stored at `data/guardrail.db` relative to the project root. The path is
configurable via the `DATABASE_URL` environment variable.

## Consequences

### Positive

- **Zero configuration** — the database file is created automatically on first startup via
  `Base.metadata.create_all()`. No `initdb`, no migration runner, no credentials.
- **Portable** — the entire scan history is a single file. Backup is `cp data/guardrail.db
  backup/`. Transfer between environments requires copying one file.
- **Satisfies free-tier requirement** — no external service, no account, no cost.
- **SQLAlchemy ORM is database-agnostic** — model classes and query code are written against the
  ORM; they are unaware of the underlying database engine.
- **Straightforward CI** — GitHub Actions and local `pytest` runs each get a fresh in-memory
  SQLite database via `DATABASE_URL=sqlite:///:memory:` without any service container.

### Negative

- **No concurrent multi-process writes** — SQLite uses file-level locking. Running multiple API
  worker processes against the same file will cause write contention. This is acceptable for
  single-node deployments; a multi-worker deployment requires PostgreSQL.
- **Not suitable for horizontal scaling** — if the tool is deployed behind a load balancer with
  multiple replicas, each replica would need its own database file or an external DB.
- **No built-in connection pooling** — `NullPool` is used in production configuration to avoid
  cross-thread connection reuse issues with SQLite.

### Upgrade Path

Switching to PostgreSQL requires exactly one change:

```bash
# .env or environment variable
DATABASE_URL=postgresql+psycopg2://user:password@host:5432/guardrail
```

No ORM model, query, or migration code changes are needed. The schema is expressed via
SQLAlchemy `Column` definitions and created via `create_all()` or Alembic migrations.
