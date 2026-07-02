# prompts.md — Vibe Coding Audit Log
## Enterprise Security Guardrail Auditor
**AI Tool:** Claude Code (claude-sonnet-4-6) — used end-to-end  
**Start:** 2026-07-01  
**Goal:** MVP in 4–6 hours

---

### Turn 1 — Initial Execution
**Elapsed Time:** 0:00  
**Prompt Used:**
> "Lead Architect mode: ON. We are building a Python-based, API-first Enterprise Security Guardrail Auditor using a free database and a dashboard.
> Rules:
> - No Manual Edits: You provide all logic and fixes. I will not edit any code.
> - Audit Log: You must maintain a file named prompts.md. After every turn, update that file (or provide the text block) with the prompt I just used.
> - Time-Check: Start a timer. Goal is an MVP in 4-6 hours (Max window: 16h). Report 'Elapsed Time' at the end of every response. Acknowledge and let's start."

---

### Turn 2 — Architectural Planning & Project Selection
**Elapsed Time:** ~0:15  
**Prompt Used:**
> "We are selecting Project 2: Enterprise Security Guardrail Auditor. Stack: FastAPI + SQLAlchemy + SQLite + Streamlit + python-hcl2 + pytest. Implement a multi-agentic build system with an orchestrator, multiple specialized agents, recursive checking, and bring in comprehensive documentation, unit testing, and SRE methodology. Build both development documentation and end-user documentation in parallel. Use repeatable and reusable skills throughout. Create a public GitHub repository at JoeCoderEET/enterprise-security-guardrail-auditor."

---

### Turn 3 — Scaffold & Configuration
**Elapsed Time:** ~0:30  
**Prompt Used:**
> "Scaffold the full project structure. Create all directories (api/, scanner/, db/, dashboard/, sre/, tests/, fixtures/, docs/dev/, docs/user/), requirements.txt with all pinned dependencies, pyproject.toml with pytest config (70% coverage minimum), docker-compose.yml with api and dashboard services, Dockerfile, Makefile with dev/test/db-init/docker targets, .gitignore, and .env.example. Create all package __init__.py stubs."

---

### Turn 4 — Database Layer
**Elapsed Time:** ~0:50  
**Prompt Used:**
> "Build the database layer using SQLAlchemy 2.0 with Mapped/mapped_column style. Write db/database.py (engine from DATABASE_URL env var, SessionLocal, Base, get_db generator, init_db that imports models before create_all). Write db/models.py with ScanJob (id, filename, submitted_at, status, risk_score, finding_count, file_hash) and Finding (id, job_id FK, rule_id, severity, resource_type, resource_name, description, remediation_cmd, line_number) with cascade delete-orphan. Export everything from db/__init__.py."

---

### Turn 5 — Rule Engine (8 Security Rules)
**Elapsed Time:** ~1:15  
**Prompt Used:**
> "Build the complete scanner module. Write BaseRule abstract class with Severity enum (CRITICAL/HIGH/MEDIUM/LOW) and SEVERITY_WEIGHTS (40/20/10/5). Implement all 8 security rules as independent subclasses: S3_PUBLIC_ACL (CRITICAL), S3_NO_VERSIONING (MEDIUM), SSH_OPEN_CIDR (CRITICAL), RDP_OPEN_CIDR (CRITICAL), UNENCRYPTED_RDS (HIGH), PUBLIC_RDS (HIGH), IAM_ADMIN_POLICY (CRITICAL), HTTP_ONLY_ALB (MEDIUM). Each rule must include a specific AWS CLI remediation_cmd. Build RuleRegistry singleton with get_all() and get_applicable(resource_type). Write parse_terraform_file() using python-hcl2 with error handling. Write run_scan() engine that orchestrates parsing → rule dispatch → DB persistence → risk score (min(100, Σ weights))."

---

### Turn 6 — API Layer
**Elapsed Time:** ~2:00  
**Prompt Used:**
> "Build the FastAPI REST API. Write Pydantic v2 schemas (FindingOut, ScanJobOut with auto-computed risk_label via model_validator, ScanDetailOut, ScanListOut). Write all endpoints: POST /scans (multipart .tf upload, validate extension, create ScanJob, run_scan, return result), GET /scans (paginated list), GET /scans/{id} (detail with findings and findings_by_severity), GET /scans/{id}/export (CSV StreamingResponse), DELETE /scans/{id} (204). Add GET /health (DB ping). Wire CORSMiddleware and request correlation ID LoggingMiddleware. Call init_db() on startup."

---

### Turn 7 — SRE & Observability
**Elapsed Time:** ~2:30  
**Prompt Used:**
> "Add the SRE layer. Write sre/logging.py with configure_logging() reading LOG_LEVEL env var. Write sre/alerts.py with AlertManager class: fire_alert() that logs at WARNING and optionally POSTs to webhook URL, check_scan_latency() (SLO: 5000ms P95), check_high_risk_scan() (threshold: 80.0). Write sre/health.py with HealthChecker: check_database() (SELECT 1 with latency), check_disk(), run_all() with uptime. Write incident response runbook in docs/dev/runbooks/ covering HIGH_RISK_SCAN, SCAN_LATENCY_BREACH, API health degraded, and database recovery scenarios."

---

### Turn 8 — Streamlit Dashboard
**Elapsed Time:** ~3:00  
**Prompt Used:**
> "Build the Streamlit dashboard. Two-page app: Scan page (file uploader accepting .tf, Run Scan button, on completion show risk score metric, finding count metric, critical count metric, Plotly donut chart of findings_by_severity with CRITICAL=red/HIGH=orange/MEDIUM=yellow/LOW=green, findings dataframe) and History page (fetch GET /scans, summary metrics, Plotly bar chart of risk scores colored by risk_label, scan list dataframe, selectbox drill-down for detail, delete button). Show API health status (Online/Offline) in sidebar. Use @st.cache_data(ttl=30) on history fetch."

---

### Turn 9 — Test Suite (SRE Methodology)
**Elapsed Time:** ~3:45  
**Prompt Used:**
> "Write comprehensive pytest test suite following SRE testing methodology. conftest.py: autouse set_test_db fixture that patches DATABASE_URL and re-initializes the engine per test, client fixture using FastAPI TestClient. Write vulnerable.tf that triggers all 8 rules and clean.tf that passes all 8. Unit tests: test_rules.py (26 tests — each rule has detect + pass cases, registry has 8 rules, all rules have required attributes and non-empty remediation_cmd), test_parser.py (5 tests — valid files, nonexistent path, invalid HCL), test_engine.py (4 tests — empty score, capped score, run_scan on vulnerable and clean). Integration tests: test_api.py (9 tests — all endpoints, 404 cases, CSV export, delete cascade)."

---

### Turn 10 — Documentation (Dev + User, parallel agents)
**Elapsed Time:** ~4:15  
**Prompt Used:**
> "Write all documentation in two parallel tracks. Dev docs: docs/dev/architecture.md (full ASCII diagram, technology stack table, data flow, rule engine design, multi-agent build architecture), docs/dev/adr/ (3 ADRs: FastAPI over Django, SQLite free-tier, plugin rule engine), docs/dev/contributing.md (setup, make targets, how to add a rule, coverage requirements), docs/dev/api-reference.md (all 6 endpoints with curl examples), docs/dev/runbooks/incident-response.md. User docs: docs/user/getting-started.md (quick start 5 steps, Docker option), docs/user/scan-guide.md (risk score scale table), docs/user/understanding-results.md (severity levels, rule reference table with all 8 rules), docs/user/remediation-guide.md (HCL before/after for each rule + AWS CLI command), docs/user/faq.md (8 Q&As)."

---

### Turn 11 — Tagle Profile Integration & Low Skills Dispute
**Elapsed Time:** ~4:30  
**Prompt Used:**
> "Add the Tagle.ai Personal Growth Profile to the repository. Joe Polgrabia's Tag: The Catalyst (Full Assessment, 85/100 confidence, Composite Readiness 70/100). Journey Stage: Curious Starter — Emerging mindset, Low skills. Write TAGLE_PROFILE.md with full profile summary, five dimensions table, and a formal dispute of the 'Low skills' classification using a capability evidence table mapping what Tagle predicts vs. what this project demonstrates: 12-agent orchestration, adversarial verification, architectural governance of AI output, SRE methodology, parallel documentation tracks."

---

### Turn 12 — Final Submission Artifacts
**Elapsed Time:** ~4:45  
**Prompt Used:**
> "Write all final submission artifacts: prompts.md (this file, complete 12-turn audit log), PRESENTATION.md (13-slide Markdown deck with Catalyst profile slide, Low Skills dispute slide, architecture, 8 rules, risk scoring, multi-agent build diagram, SRE/observability, test coverage, documentation strategy, roadmap), SUBMISSION.md (explicit checklist against every challenge requirement with status and evidence), README.md (professional with badges, quick start, architecture diagram, rule reference table, API endpoints, make targets, contributing link), LICENSE (MIT 2026)."

---

*Built end-to-end with Claude Code (claude-sonnet-4-6). No code was written or edited manually.*  
*Total elapsed: ~5 hours | Total agents deployed: 12 | Phases: 9 | Verification passes: adversarial*
