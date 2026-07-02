# Architecture Overview

## System Summary

Enterprise Security Guardrail Auditor is a Python-based, API-first tool that scans Terraform
configuration files against a library of 8 security rules, produces a 0–100 risk score, and
presents findings via a REST API and Streamlit dashboard.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────┐
│                   User / DevOps Engineer                     │
└──────────────────────────┬──────────────────────────────────┘
                           │ Browser / API Client
                           ▼
┌─────────────────────────────────────────────────────────────┐
│              Streamlit Dashboard  (:8501)                    │
│  ┌─────────────────┐   ┌──────────────────────────────────┐ │
│  │   Scan Page     │   │      History / Detail Page       │ │
│  └────────┬────────┘   └─────────────────┬────────────────┘ │
└───────────┼─────────────────────────────┼───────────────────┘
            │ HTTP REST (requests)         │
            ▼                             ▼
┌─────────────────────────────────────────────────────────────┐
│              FastAPI REST API  (:8000)                       │
│  POST /scans   GET /scans   GET /scans/{id}                 │
│  GET /health   GET /scans/{id}/export   DELETE /scans/{id}  │
│  ┌──────────────────────────────────────────────────────┐   │
│  │   LoggingMiddleware (correlation_id, duration_ms)    │   │
│  └──────────────────────────────────────────────────────┘   │
└──────────────────────────┬──────────────────────────────────┘
                           │ run_scan()
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                    Scanner Engine                            │
│  ┌────────────────────┐   ┌────────────────────────────┐   │
│  │   HCL2 Parser      │   │     Rule Registry          │   │
│  │ parse_terraform()  │   │  8 Rules × each resource   │   │
│  └────────────────────┘   └────────────────────────────┘   │
│              ┌────────────────────────┐                     │
│              │   compute_risk_score() │                     │
│              │   min(100, Σ weights)  │                     │
│              └────────────────────────┘                     │
└──────────────────────────┬──────────────────────────────────┘
                           │ SQLAlchemy ORM
                           ▼
┌─────────────────────────────────────────────────────────────┐
│           SQLite  (data/guardrail.db)                        │
│   scan_jobs table         findings table                     │
└─────────────────────────────────────────────────────────────┘
┌─────────────────────────────────────────────────────────────┐
│                      SRE Layer                               │
│  Structured Logging │ AlertManager │ HealthChecker │ SLOs   │
└─────────────────────────────────────────────────────────────┘
```

## Technology Stack

| Layer | Technology | Version | Rationale |
|-------|-----------|---------|-----------|
| API Framework | FastAPI | 0.115 | Auto OpenAPI docs, Pydantic v2 native, async-ready |
| Database | SQLite + SQLAlchemy | 2.0 | Zero config, portable, free-tier, single-node sufficient |
| HCL Parser | python-hcl2 | 4.3 | Pure Python HCL2 parser, no native deps |
| Dashboard | Streamlit | 1.38 | Python-native, minimal frontend code required |
| Charts | Plotly | 5.24 | Interactive charts from Python dicts |
| Testing | pytest + TestClient | 8.3 | Sync TestClient avoids async complexity in tests |

## Data Flow

1. User uploads `.tf` file via Dashboard or `POST /scans`
2. API creates a `ScanJob` record with `status=running`
3. Scanner engine calls `parse_terraform_file()` → `list[ParsedResource]`
4. `RuleRegistry` runs all applicable rules against each resource → `list[RuleFinding]`
5. Findings are persisted to SQLite; `ScanJob` is updated (`status=complete`, `risk_score`, `finding_count`)
6. API returns `ScanJobOut` with `risk_score`, `risk_label`, and `finding_count`
7. SRE `AlertManager` fires a webhook if `risk_score >= 80` or scan latency exceeds 5 s

## Rule Engine Design (Open/Closed Principle)

The rule engine uses an abstract `BaseRule` class. Each rule is an independent subclass with a
`check()` method. `RuleRegistry` holds all active rules. Adding a new rule requires only:

1. Subclass `BaseRule` in `scanner/rules/your_rule.py`
2. Set `rule_id`, `name`, `severity`, and `supported_resource_types`
3. Implement `check()` returning `list[RuleFinding]`
4. Register the class in `RuleRegistry.__init__`
5. Write unit tests

Existing engine, parser, and API code is never touched when adding a rule.

## Database Schema

### `scan_jobs`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID (TEXT) | Primary key |
| `filename` | TEXT | Original filename |
| `status` | TEXT | `running` / `complete` / `failed` |
| `risk_score` | INTEGER | 0–100 |
| `risk_label` | TEXT | `LOW` / `MEDIUM` / `HIGH` / `CRITICAL` |
| `finding_count` | INTEGER | Total findings across all rules |
| `created_at` | DATETIME | UTC timestamp |
| `completed_at` | DATETIME | UTC timestamp, nullable |

### `findings`

| Column | Type | Notes |
|--------|------|-------|
| `id` | UUID (TEXT) | Primary key |
| `scan_id` | TEXT | Foreign key → `scan_jobs.id` |
| `rule_id` | TEXT | Rule identifier (e.g., `TF-S3-001`) |
| `rule_name` | TEXT | Human-readable rule name |
| `severity` | TEXT | `LOW` / `MEDIUM` / `HIGH` / `CRITICAL` |
| `resource_type` | TEXT | Terraform resource type |
| `resource_name` | TEXT | Logical resource name from .tf file |
| `message` | TEXT | Remediation-oriented description |
| `remediation` | TEXT | Specific remediation guidance |

## SRE Layer

The SRE layer (`sre/`) is orthogonal to the core scan path and provides three capabilities:

- **Structured Logging** — every request is tagged with a `correlation_id` (UUID) and
  `duration_ms`; log records are emitted as JSON for ingestion into any log aggregator.
- **AlertManager** — evaluates configurable thresholds after each scan completion and fires
  webhook notifications. Default thresholds: `risk_score >= 80` triggers `HIGH_RISK_SCAN`;
  scan duration `> 5000 ms` triggers `SCAN_LATENCY_BREACH`.
- **HealthChecker** — `GET /health` returns component-level status for `api`, `database`, and
  `scanner`, plus an `uptime_seconds` counter. Used by load-balancer probes and the SLO monitor.

## Multi-Agent Build Architecture

This project was built entirely via Claude Code using a 12-agent orchestration pipeline:

- The Orchestrator directed specialized agents for each domain (API, scanner, SRE, docs, tests).
- Parallel execution: API and SRE agents ran simultaneously; dev-docs and user-docs agents ran
  simultaneously in a second wave.
- Three adversarial verification agents ran after code completion to check cross-layer consistency
  (schema ↔ API, rules ↔ tests, SRE thresholds ↔ runbook).
