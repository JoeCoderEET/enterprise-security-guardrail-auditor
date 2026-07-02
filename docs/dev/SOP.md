# Standard Operating Procedure
## Enterprise Security Guardrail Auditor

**Version:** 1.0  
**Owner:** Security Platform Team  
**Updated:** 2026-07-01

---

## 1. Purpose

This SOP defines the procedures for installing, operating, maintaining, and troubleshooting the Enterprise Security Guardrail Auditor service. It covers both local development and Docker-based deployment.

---

## 2. Prerequisites

| Requirement | Version | Check |
|-------------|---------|-------|
| Python | 3.11+ | `python3 --version` |
| pip | 23+ | `pip --version` |
| make | any | `make --version` |
| Docker + Compose | 24+ | `docker --version` |
| Git | any | `git --version` |
| Disk space | 500 MB free | `df -h .` |

---

## 3. Installation Procedures

### 3.1 Local Development Setup

```bash
# 1. Clone the repository
git clone https://github.com/JoeCoderEET/enterprise-security-guardrail-auditor.git
cd enterprise-security-guardrail-auditor

# 2. Create and activate a virtual environment
python3 -m venv .venv
source .venv/bin/activate        # Linux/macOS
# .venv\Scripts\activate         # Windows

# 3. Install all dependencies
make install

# 4. Copy and review environment variables
cp .env.example .env
# Edit .env as needed (see Section 4)

# 5. Initialize the database
make db-init

# 6. Verify installation with tests
make test
```

**Expected output:** `X passed` with coverage ≥ 70%.

### 3.2 Docker Deployment

```bash
# Build and start both services
make docker-up

# Verify services are running
docker ps
# Should show: guardrail-api (:8000) and guardrail-dashboard (:8501)

# Check logs
docker logs guardrail-api
docker logs guardrail-dashboard
```

### 3.3 Verify Deployment

```bash
# Health check
curl http://localhost:8000/health

# Expected response:
# {"status": "healthy", "db": "connected", "version": "1.0.0"}
```

---

## 4. Environment Variables

| Variable | Default | Description |
|----------|---------|-------------|
| `DATABASE_URL` | `sqlite:///./data/guardrail.db` | SQLite DB path (absolute or relative) |
| `LOG_LEVEL` | `INFO` | Logging level: DEBUG / INFO / WARNING / ERROR |
| `ALERT_WEBHOOK_URL` | *(unset)* | Optional webhook URL for AlertManager notifications |
| `PORT` | `8000` | API listen port (Docker/uvicorn) |

**Example `.env` file:**
```dotenv
DATABASE_URL=sqlite:///./data/guardrail.db
LOG_LEVEL=INFO
ALERT_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
```

---

## 5. Service Start / Stop Procedures

### 5.1 Local Services

| Action | Command |
|--------|---------|
| Start API | `make dev-api` |
| Start Dashboard | `make dev-dashboard` |
| Stop | `Ctrl+C` in terminal |

### 5.2 Docker Services

| Action | Command |
|--------|---------|
| Start all | `make docker-up` |
| Stop all | `make docker-down` |
| Restart API | `docker restart guardrail-api` |
| View API logs | `docker logs -f guardrail-api` |
| View dashboard logs | `docker logs -f guardrail-dashboard` |

---

## 6. Routine Operations

### 6.1 Running a Terraform Scan via Dashboard

1. Open browser to http://localhost:8501
2. Verify sidebar shows **"API: Online"**
3. Select **Scan** from the navigation
4. Click **Browse files** and select a `.tf` file
5. Click **Run Scan**
6. Review:
   - Risk Score (0–100) and label (LOW / MEDIUM / HIGH / CRITICAL)
   - Finding count and critical count
   - Donut chart breakdown by severity
   - Findings table with remediation commands

### 6.2 Running a Scan via API (CI/CD)

```bash
# Upload and scan a Terraform file
curl -X POST http://localhost:8000/scans \
  -F "file=@path/to/main.tf" \
  | jq '{risk_score, risk_label, finding_count}'

# Fail CI if CRITICAL
RISK=$(curl -s -X POST http://localhost:8000/scans \
  -F "file=@main.tf" | jq -r '.risk_label')
if [ "$RISK" = "CRITICAL" ] || [ "$RISK" = "HIGH" ]; then
  echo "SCAN FAILED: $RISK risk level detected"
  exit 1
fi
```

### 6.3 Viewing Scan History

```bash
# API
curl http://localhost:8000/scans | jq '.items[] | {filename, risk_score, risk_label}'

# Dashboard
# Navigate to History page at http://localhost:8501
```

### 6.4 Exporting Findings to CSV

```bash
# Replace {scan_id} with actual ID from previous scan
curl http://localhost:8000/scans/{scan_id}/export -o findings.csv
```

### 6.5 Deleting a Scan Record

```bash
curl -X DELETE http://localhost:8000/scans/{scan_id}
# Returns 204 No Content on success
```

---

## 7. Health Monitoring

### 7.1 Health Check Endpoint

```bash
curl http://localhost:8000/health
```

**Response fields:**
- `status` — `healthy` | `degraded` | `unavailable`
- `db` — `connected` | `error: <message>`
- `disk` — `ok` | `low: <free_bytes>`
- `uptime_seconds` — time since process start

### 7.2 SLO Thresholds

| SLO | Threshold | Alert Trigger |
|-----|-----------|---------------|
| Scan latency (p95) | < 5,000ms | > 5,000ms |
| High-risk alert | threshold | risk_score ≥ 80 |
| API error rate | < 1% | > 1% over 5 min window |

### 7.3 Log Format

Every request produces a structured log line:
```json
{
  "event": "request_completed",
  "method": "POST",
  "path": "/scans",
  "status_code": 200,
  "duration_ms": 245,
  "correlation_id": "a1b2c3d4-e5f6-...",
  "level": "info",
  "timestamp": "2026-07-01T14:23:45Z"
}
```

Use `correlation_id` from the `X-Correlation-ID` response header to trace a request through logs.

---

## 8. Backup and Recovery

### 8.1 Database Backup

The database is a single SQLite file. Back it up with a filesystem copy.

```bash
# One-time backup
cp data/guardrail.db backups/guardrail-$(date +%Y%m%d-%H%M%S).db

# Cron backup (daily at 2am)
0 2 * * * cp /path/to/data/guardrail.db /path/to/backups/guardrail-$(date +\%Y\%m\%d).db
```

### 8.2 Database Recovery

```bash
# Stop the API service first
docker stop guardrail-api   # or Ctrl+C if running locally

# Restore from backup
cp backups/guardrail-20260701-020000.db data/guardrail.db

# Restart
docker start guardrail-api
```

### 8.3 Reinitialize from Scratch

```bash
rm -f data/guardrail.db
make db-init
```

---

## 9. Updating the Application

```bash
# Pull latest changes
git pull origin main

# Reinstall dependencies (if requirements.txt changed)
make install

# Run migrations if models changed
# (currently manual — apply alembic migrations or reinitialize)
make db-init  # WARNING: drops all data

# Run tests to verify
make test

# Restart services
make docker-down && make docker-up
```

---

## 10. Adding a New Security Rule

See [docs/dev/contributing.md](contributing.md) for full details. Quick reference:

1. Create `scanner/rules/my_rule.py`:
   ```python
   from scanner.rules.base import BaseRule, Severity, RuleFinding
   
   class MyNewRule(BaseRule):
       rule_id = "MY_RULE_ID"
       severity = Severity.HIGH
       description = "What this catches"
       resource_types = ["aws_my_resource"]
   
       def check(self, resource_type, resource_name, config):
           findings = []
           if config.get("bad_setting") is True:
               findings.append(RuleFinding(
                   rule_id=self.rule_id,
                   severity=self.severity,
                   resource_type=resource_type,
                   resource_name=resource_name,
                   description="Found bad_setting=true",
                   remediation_cmd="aws myservice update --setting good"
               ))
           return findings
   ```

2. Register in `scanner/rules/registry.py`:
   ```python
   from scanner.rules.my_rule import MyNewRule
   # In RuleRegistry.__init__:
   self.register(MyNewRule())
   ```

3. Add test cases in `tests/unit/test_rules.py`

4. Run `make test` and verify coverage ≥ 70%

---

## 11. Troubleshooting

### API returns 500 on POST /scans
1. Check `LOG_LEVEL=DEBUG` and inspect logs for the correlation_id
2. Verify `.tf` file is valid HCL2: `python3 -c "import hcl2; hcl2.load(open('file.tf'))"`
3. Verify database is initialized: `ls -la data/guardrail.db`
4. If DB is corrupt: follow Section 8.3 to reinitialize

### Dashboard shows "API: Offline"
1. Confirm API is running: `curl http://localhost:8000/health`
2. Check Docker networking: `docker network inspect guardrail-net`
3. Verify `API_BASE_URL` in dashboard config points to correct host

### Tests fail with database errors
1. Verify `set_test_db` fixture is active (tests/conftest.py `autouse=True`)
2. Check for leftover test DB: `rm -f /tmp/guardrail_test_*.db`
3. Re-run with verbose: `pytest -v tests/`

### Coverage below 70%
1. Run `pytest --cov=. --cov-report=html` to generate coverage report
2. Open `htmlcov/index.html` to identify uncovered lines
3. Add test cases to bring coverage above threshold

---

## 12. Escalation Path

| Severity | Owner | Response Time |
|----------|-------|---------------|
| P1 — API down | On-call engineer | 15 minutes |
| P2 — High risk scan alert (≥80) | Security team | 1 hour |
| P3 — Latency SLO breach | Platform team | 4 hours |
| P4 — Disk low warning | Platform team | Next business day |

See [incident-response.md](runbooks/incident-response.md) for detailed runbooks.

---

## 13. Contact

**Maintainer:** Joe Polgrabia  
**GitHub Issues:** https://github.com/JoeCoderEET/enterprise-security-guardrail-auditor/issues  
**Email:** jpolgrabia@yahoo.ca
