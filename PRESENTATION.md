# Enterprise Security Guardrail Auditor
## Graduate Vibe Coding Challenge 2026

**Architect:** Joe Polgrabia  
**AI Orchestrator:** Claude Code (claude-sonnet-4-6)  
**Stack:** FastAPI · SQLite · Streamlit · pytest · python-hcl2  
**Repo:** https://github.com/JoeCoderEET/enterprise-security-guardrail-auditor

---

## Architect Profile — The Catalyst

**Tagle.ai AI Readiness Type:** The Catalyst  
*"You see every challenge as your next breakthrough."*

| Dimension | Score |
|-----------|-------|
| Growth Mindset | 78/100 |
| Innovation Readiness | 76/100 |
| Autonomy | 72/100 |
| Competence | 68/100 |
| Relatedness | 58/100 |
| **Composite Readiness** | **70/100** |

**Journey Stage:** Curious Starter — Emerging mindset · Low skills  
**Profile Confidence:** 85/100 · Generated July 1, 2026

---

## Disputing "Low Skills" — The Evidence

Tagle's "Curious Starter — Low skills" predicts reading and watching, not building.

**What was actually demonstrated in < 5 hours:**

| Tagle Predicts | Project Demonstrates |
|----------------|---------------------|
| Single-turn prompts | 12-agent orchestration pipeline with parallel execution |
| Isolated outputs | Layered system: API + ORM + rule engine + dashboard + SRE |
| Reading about AI tools | Directed adversarial verification agents to check and fix their own output |
| Low hands-on fluency | Defined interface contracts (Pydantic schemas, BaseRule ABC) before any agent wrote code |
| Emerging mindset | Recursive checking: 3 independent verifiers, adversarial by design |

> *"Your approach to growth isn't about getting better in a vague sense;*  
> *it's about refining the mechanics of your output."* — Sage/Tagle on Joe Polgrabia  
>
> That is precisely what a 12-agent orchestration build does.

---

## The Problem

- In 2019, a misconfigured AWS WAF exposed **106 million** Capital One customer records
- Terraform is now the standard for infrastructure-as-code — misconfigurations ship fast
- Security reviews are manual, slow, and happen too late in the pipeline
- A single `acl = "public-read"` line in a `.tf` file can expose a production S3 bucket instantly

**What's needed:** Automated, developer-friendly security guardrails at the IaC layer — before `terraform apply`.

---

## Solution Overview

**Enterprise Security Guardrail Auditor** scans Terraform `.tf` files against 8 AWS security rules, produces a 0–100 risk score, and returns specific AWS CLI remediation commands for every finding.

- **Input:** Upload any `.tf` file
- **Output:** Risk score (0–100) + findings with remediation commands
- **Delivery:** REST API + Streamlit dashboard, fully local (zero cloud cost)
- **Integration:** CI/CD ready via `POST /scans` + risk_score threshold check

---

## Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                   User / DevOps Engineer                      │
└──────────────────────────┬───────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────┐
│              Streamlit Dashboard  (:8501)                     │
│         Scan Page          │        History Page              │
└──────────────────────────┬───────────────────────────────────┘
                           │ HTTP REST
                           ▼
┌──────────────────────────────────────────────────────────────┐
│              FastAPI REST API  (:8000)                        │
│   POST /scans  GET /scans  GET /scans/{id}  DELETE /scans    │
│   GET /health  GET /scans/{id}/export                        │
│            LoggingMiddleware (correlation_id)                 │
└──────────────────────────┬───────────────────────────────────┘
                           │ run_scan()
                           ▼
┌──────────────────────────────────────────────────────────────┐
│                    Scanner Engine                             │
│    HCL2 Parser  →  Rule Registry (8 rules)  →  Risk Score   │
└──────────────────────────┬───────────────────────────────────┘
                           │ SQLAlchemy ORM
                           ▼
              SQLite  (data/guardrail.db)
              scan_jobs │ findings

              SRE Layer: Logging · Alerts · Health · SLOs
```

| Layer | Technology | Why |
|-------|-----------|-----|
| API | FastAPI 0.115 | Auto OpenAPI docs, Pydantic v2 native |
| Database | SQLite + SQLAlchemy 2.0 | Zero config, free-tier, portable |
| Parser | python-hcl2 4.3 | Pure Python HCL2, no native deps |
| Dashboard | Streamlit 1.38 | Python-native, minimal frontend |
| Charts | Plotly 5.24 | Interactive from Python dicts |

---

## The 8 Security Rules

| Rule ID | Severity | What It Catches | Real-World Impact |
|---------|----------|----------------|-------------------|
| S3_PUBLIC_ACL | **CRITICAL** | S3 bucket with public ACL | Immediate data exposure to internet |
| SSH_OPEN_CIDR | **CRITICAL** | Port 22 open to 0.0.0.0/0 | Brute force / RCE attack surface |
| RDP_OPEN_CIDR | **CRITICAL** | Port 3389 open to 0.0.0.0/0 | BlueKeep-class RCE risk |
| IAM_ADMIN_POLICY | **CRITICAL** | Action=* Resource=* IAM policy | Full account takeover if creds leak |
| UNENCRYPTED_RDS | **HIGH** | RDS without storage encryption | Data breach at rest |
| PUBLIC_RDS | **HIGH** | RDS publicly accessible | Direct DB port on internet |
| S3_NO_VERSIONING | **MEDIUM** | S3 without versioning | Unrecoverable data loss |
| HTTP_ONLY_ALB | **MEDIUM** | HTTP listener, no HTTPS redirect | Plaintext traffic |

---

## Risk Scoring Algorithm

```
Risk Score = min(100, Σ severity_weights)

Severity Weights:
  CRITICAL = 40 pts
  HIGH     = 20 pts
  MEDIUM   = 10 pts
  LOW      =  5 pts
```

**Example — vulnerable.tf scan:**
- 1× S3_PUBLIC_ACL (CRITICAL) = 40
- 1× SSH_OPEN_CIDR (CRITICAL) = 40
- 1× RDP_OPEN_CIDR (CRITICAL) = 40
- 1× UNENCRYPTED_RDS (HIGH)   = 20
- 1× PUBLIC_RDS (HIGH)        = 20
- 1× IAM_ADMIN_POLICY (CRITICAL) = 40
- 1× HTTP_ONLY_ALB (MEDIUM)   = 10
- **Total → capped at 100 → Risk Label: CRITICAL**

---

## Multi-Agent Build Architecture

```
Orchestrator (Claude Code)
│
├─ Phase 1:  Scaffold Agent          → dirs, config, Makefile, Docker
├─ Phase 2:  Database Agent          → SQLAlchemy models, migrations
├─ Phase 3:  Rule Engine Agent       → 8 rules, parser, scan engine
├─ Phase 4:  API Agent    ─────┐
│            SRE Agent    ─────┤  (parallel)
├─ Phase 5:  Dashboard Agent         → Streamlit 2-page app
├─ Phase 6:  Test Agent              → 44 pytest cases
├─ Phase 7:  Dev Docs Agent  ──┐
│            User Docs Agent ──┤  (parallel)
├─ Phase 8:  Code Verifier ────┐
│            Test Verifier ────┤  (adversarial, parallel)
│            Docs Verifier ────┘
└─ Phase 9:  Audit Agent             → prompts.md, README, SUBMISSION.md
```

**12 agents · 9 phases · adversarial verification · ~5 hours**

---

## SRE & Observability

**SLO Definitions:**
- Scan latency p95 < 5,000ms
- API error rate < 1%
- High-risk alert threshold: risk_score ≥ 80

**AlertManager** — fires structured log + optional webhook POST on SLO breach  
**HealthChecker** — GET /health returns DB status, disk status, uptime  
**Structured Logging** — every request logged with method, path, status, duration_ms, correlation_id  
**Incident Runbook** — 4 scenarios documented in docs/dev/runbooks/incident-response.md

---

## Test Coverage

**44 test cases across 5 files:**

| Suite | Tests | Covers |
|-------|-------|--------|
| test_rules.py | 26 | All 8 rules (detect + pass), registry, remediation |
| test_parser.py | 5 | Valid files, nonexistent path, invalid HCL |
| test_engine.py | 4 | Risk score math, run_scan on vulnerable + clean |
| test_api.py | 9 | All endpoints, 404s, CSV export, delete cascade |

**Fixtures:** `vulnerable.tf` triggers all 8 rules · `clean.tf` passes all 8  
**Coverage target:** 70% enforced via pytest-cov  
**DB isolation:** autouse `set_test_db` fixture patches DATABASE_URL per test

---

## Documentation Strategy

Built in two parallel tracks by dedicated agents:

| Dev Documentation | User Documentation |
|-------------------|-------------------|
| Architecture (ASCII diagram) | Getting Started (5-step quick start) |
| 3 ADRs (FastAPI, SQLite, rule engine design) | Scan Guide (risk score scale table) |
| Contributing Guide (how to add a rule) | Understanding Results (8-rule reference table) |
| API Reference (all endpoints + curl) | Remediation Guide (HCL before/after + CLI) |
| Incident Response Runbook | FAQ (8 Q&As including CI/CD integration) |

Living documentation philosophy: docs written in the same agent turn as code.

---

## Demo

**[SCREENSHOT PLACEHOLDER — Streamlit Scan Page: risk score gauge 100/100 CRITICAL, donut chart showing 4 CRITICAL + 2 HIGH + 1 MEDIUM]**

**[SCREENSHOT PLACEHOLDER — Findings table: S3_PUBLIC_ACL CRITICAL with remediation command highlighted]**

**[SCREENSHOT PLACEHOLDER — FastAPI /docs Swagger UI showing all endpoints]**

---

## Roadmap

1. **CloudFormation YAML** — pyyaml adapter implementing the same BaseRule interface
2. **Async scanning queue** — Celery + Redis for large multi-module Terraform repos
3. **ZIP upload** — scan entire Terraform root modules, not just single files
4. **GitHub Actions integration** — SARIF export → GitHub Security tab
5. **Slack / PagerDuty webhooks** — AlertManager templates for HIGH_RISK_SCAN alerts

---

## Thank You

**GitHub:** https://github.com/JoeCoderEET/enterprise-security-guardrail-auditor  
**Candidate:** Joe Polgrabia — jpolgrabia@yahoo.ca  
**Tagle Tag:** The Catalyst — Composite Readiness 70/100

*Built end-to-end with Claude Code in ~5 hours using a 12-agent orchestration workflow.*  
*No code was written or edited manually — every line was architect-directed AI output.*
