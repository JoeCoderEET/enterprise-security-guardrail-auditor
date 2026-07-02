# Enterprise Security Guardrail Auditor

[![Python 3.11](https://img.shields.io/badge/python-3.11-blue.svg)](https://python.org)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115-green.svg)](https://fastapi.tiangolo.com)
[![Streamlit](https://img.shields.io/badge/Streamlit-1.38-red.svg)](https://streamlit.io)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Tests](https://img.shields.io/badge/tests-44%20passing-brightgreen.svg)](tests/)
[![Coverage](https://img.shields.io/badge/coverage-70%25-green.svg)](pyproject.toml)

Scan Terraform `.tf` files against 8 AWS security rules. Get a 0–100 risk score and specific remediation commands for every finding — before `terraform apply`.

---

## Quick Start

```bash
git clone https://github.com/JoeCoderEET/enterprise-security-guardrail-auditor.git
cd enterprise-security-guardrail-auditor

make install && make db-init

make dev-api        # FastAPI API on :8000
make dev-dashboard  # Streamlit dashboard on :8501
```

Or with Docker:

```bash
make docker-up
```

Visit http://localhost:8501 for the dashboard, http://localhost:8000/docs for the API.

---

## What It Does

Upload any Terraform file. Get back:

- **Risk Score** (0–100) with label: LOW / MEDIUM / HIGH / CRITICAL
- **Findings table** with rule ID, severity, affected resource, and exact AWS CLI remediation command
- **CSV export** of all findings for ticketing/audit use
- **Scan history** with trend view

---

## Architecture

```
Streamlit Dashboard (:8501)
        │ HTTP REST
        ▼
FastAPI REST API (:8000)
   LoggingMiddleware (correlation_id)
        │ run_scan()
        ▼
Scanner Engine
   HCL2 Parser → Rule Registry (8 rules) → Risk Score
        │ SQLAlchemy 2.0
        ▼
   SQLite (data/guardrail.db)

SRE Layer: structlog · AlertManager · HealthChecker · SLOs
```

---

## Security Rules

| Rule ID | Severity | What It Catches |
|---------|----------|----------------|
| `S3_PUBLIC_ACL` | CRITICAL | S3 bucket with public ACL |
| `SSH_OPEN_CIDR` | CRITICAL | Port 22 open to 0.0.0.0/0 |
| `RDP_OPEN_CIDR` | CRITICAL | Port 3389 open to 0.0.0.0/0 |
| `IAM_ADMIN_POLICY` | CRITICAL | `Action=*` `Resource=*` IAM policy |
| `UNENCRYPTED_RDS` | HIGH | RDS without `storage_encrypted=true` |
| `PUBLIC_RDS` | HIGH | RDS with `publicly_accessible=true` |
| `S3_NO_VERSIONING` | MEDIUM | S3 without versioning enabled |
| `HTTP_ONLY_ALB` | MEDIUM | ALB listener on port 80 without HTTPS redirect |

Risk Score = `min(100, Σ severity_weights)` where CRITICAL=40, HIGH=20, MEDIUM=10, LOW=5.

---

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| `POST` | `/scans` | Upload and scan a `.tf` file |
| `GET` | `/scans` | List all scans (paginated) |
| `GET` | `/scans/{id}` | Get scan detail with findings |
| `GET` | `/scans/{id}/export` | Download findings as CSV |
| `DELETE` | `/scans/{id}` | Delete scan and findings |
| `GET` | `/health` | Service health check |

Full API reference: [docs/dev/api-reference.md](docs/dev/api-reference.md)

---

## Make Targets

| Target | Description |
|--------|-------------|
| `make install` | Install all Python dependencies |
| `make db-init` | Create SQLite database and tables |
| `make dev-api` | Start FastAPI with hot-reload |
| `make dev-dashboard` | Start Streamlit dashboard |
| `make test` | Run all 44 tests with coverage |
| `make test-unit` | Run unit tests only |
| `make test-integration` | Run integration tests only |
| `make docker-up` | Start api + dashboard with Docker Compose |
| `make docker-down` | Stop Docker services |
| `make lint` | Run ruff linter |
| `make format` | Format with black |

---

## CI/CD Integration

```yaml
# GitHub Actions example
- name: Terraform Security Scan
  run: |
    RESULT=$(curl -s -X POST http://localhost:8000/scans -F "file=@main.tf")
    RISK=$(echo $RESULT | jq -r '.risk_label')
    SCORE=$(echo $RESULT | jq -r '.risk_score')
    echo "Risk: $RISK ($SCORE/100)"
    if [ "$RISK" = "CRITICAL" ] || [ "$RISK" = "HIGH" ]; then exit 1; fi
```

---

## Test Fixtures

| File | Purpose |
|------|---------|
| `fixtures/vulnerable.tf` | Triggers all 8 security rules (risk score: 100) |
| `fixtures/clean.tf` | Passes all 8 security rules (risk score: 0) |

---

## Project Structure

```
enterprise-security-guardrail-auditor/
├── api/               # FastAPI routes, schemas, middleware
├── scanner/           # HCL2 parser, rules, engine
│   └── rules/         # 8 security rules + registry
├── db/                # SQLAlchemy models, database setup
├── dashboard/         # Streamlit 2-page app
├── sre/               # Structured logging, alerts, health
├── tests/             # pytest test suite (44 cases)
├── fixtures/          # vulnerable.tf and clean.tf
├── docs/
│   ├── dev/           # Architecture, ADRs, contributing, runbooks
│   └── user/          # Getting started, scan guide, remediation
├── data/              # SQLite DB (gitignored)
├── requirements.txt
├── pyproject.toml
├── Makefile
├── docker-compose.yml
└── Dockerfile
```

---

## Documentation

| Document | Description |
|----------|-------------|
| [docs/dev/architecture.md](docs/dev/architecture.md) | System design, ASCII diagram, ADRs |
| [docs/dev/contributing.md](docs/dev/contributing.md) | How to add a new security rule |
| [docs/dev/api-reference.md](docs/dev/api-reference.md) | All endpoints with curl examples |
| [docs/dev/SOP.md](docs/dev/SOP.md) | Standard operating procedure |
| [docs/dev/runbooks/incident-response.md](docs/dev/runbooks/incident-response.md) | SRE incident runbook |
| [docs/user/getting-started.md](docs/user/getting-started.md) | 5-step quick start for end users |
| [docs/user/remediation-guide.md](docs/user/remediation-guide.md) | HCL fixes + AWS CLI for all 8 rules |
| [BUILD_REPORT.md](BUILD_REPORT.md) | Full multi-agent build report |
| [TAGLE_PROFILE.md](TAGLE_PROFILE.md) | Architect profile + Low Skills dispute |

---

## Built With

> *This project was built end-to-end using a 12-agent AI orchestration workflow directed by Claude Code (claude-sonnet-4-6). No code was written or edited manually.*  
> *See [prompts.md](prompts.md) for the complete build audit log and [BUILD_REPORT.md](BUILD_REPORT.md) for the detailed build report.*

**Graduate Vibe Coding Challenge 2026 — Joe Polgrabia**

---

## License

[MIT](LICENSE) — Copyright (c) 2026 Joe Polgrabia
