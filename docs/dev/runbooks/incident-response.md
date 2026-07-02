# Incident Response Runbook

**Service:** Enterprise Security Guardrail Auditor
**Maintained by:** Platform / SRE Team
**Last updated:** 2026-07-01

This runbook covers the four most common operational incidents. Follow the numbered steps in
order. Do not skip verification steps — they confirm the incident is actually resolved.

---

## Alert: HIGH_RISK_SCAN

### Trigger Condition

`AlertManager` fires this alert when a completed scan has a `risk_score >= 80` (label:
`CRITICAL`). The webhook payload includes the `scan_id`, `filename`, `risk_score`, and
`finding_count`.

### Response Steps

1. **Acknowledge the alert** in your alerting channel to prevent duplicate escalation.

2. **Retrieve the scan details** to identify the specific findings:

   ```bash
   curl -s http://localhost:8000/scans/{scan_id} | jq .
   ```

   Review `findings[].severity` and `findings[].rule_id` to identify the highest-priority
   violations.

3. **Export the scan results** for ticketing and stakeholder communication:

   ```bash
   curl -OJ http://localhost:8000/scans/{scan_id}/export
   ```

4. **Notify the owning team.** Identify the team responsible for the scanned Terraform file
   (check the filename and CI context in the alert payload). Share the exported JSON and the
   `risk_score`.

5. **Create a remediation ticket** with:
   - Link to scan export
   - List of CRITICAL and HIGH findings with their `remediation` fields
   - SLA: CRITICAL findings must be remediated within 24 hours; HIGH within 72 hours.

6. **If the scan represents an active infrastructure change** (e.g., a Terraform plan about to
   be applied), coordinate with the owning team to block the apply until findings are resolved.

7. **After remediation**, request a re-scan of the corrected `.tf` file:

   ```bash
   curl -X POST http://localhost:8000/scans -F "file=@fixed.tf"
   ```

   Confirm the new `risk_score` is below 80.

### Verification

- Re-scan returns `risk_score < 80` and `risk_label` of `LOW`, `MEDIUM`, or `HIGH`.
- No new `HIGH_RISK_SCAN` alert fires within 10 minutes of re-scan.
- Remediation ticket is linked to the original alert in your alerting system.

---

## Alert: SCAN_LATENCY_BREACH

### Trigger Condition

`AlertManager` fires this alert when a scan takes longer than **5000 ms** (5 seconds) to
complete. Baseline scan latency for typical Terraform files is under 200 ms. A breach suggests
an abnormally large file, a resource starvation event, or a database write bottleneck.

### Response Steps

1. **Acknowledge the alert** to prevent duplicate escalation.

2. **Check recent scan durations** by inspecting structured logs. The `duration_ms` field is
   present on every `POST /scans` log line:

   ```bash
   grep '"duration_ms"' /var/log/guardrail/api.log | tail -20 | jq '{id:.correlation_id, ms:.duration_ms, file:.filename}'
   ```

3. **Identify the slow scan.** The alert payload includes the `correlation_id`. Search for it:

   ```bash
   grep '"correlation_id":"<id>"' /var/log/guardrail/api.log | jq .
   ```

4. **Check file size.** An unusually large `.tf` file (> 500 KB) is the most common cause.
   Retrieve the scan record and check `filename`:

   ```bash
   curl -s http://localhost:8000/scans/{scan_id} | jq '{filename, finding_count, risk_score}'
   ```

5. **Check system resources** on the API host:

   ```bash
   top -bn1 | head -20
   df -h /
   ```

   If CPU is saturated or disk is full, escalate to infrastructure team immediately.

6. **If a single large file is the cause,** consider whether file-size limits should be
   enforced. A 1 MB upload limit can be added to the FastAPI route as a stopgap:

   ```python
   # api/routes/scans.py
   MAX_FILE_SIZE = 1 * 1024 * 1024  # 1 MB
   ```

7. **If the latency is consistent across many scans** (not a one-off large file), check whether
   a database query is performing a full table scan. Run:

   ```bash
   sqlite3 data/guardrail.db "EXPLAIN QUERY PLAN SELECT * FROM scan_jobs ORDER BY created_at DESC;"
   ```

   Ensure the `created_at` column is indexed.

8. **Restart the API** if resource leak is suspected:

   ```bash
   make dev   # development
   # or
   docker-compose restart api   # containerized
   ```

### Verification

- `GET /health` returns `status: healthy` with all components green.
- Next scan on a normally sized file (< 50 KB) completes in under 500 ms.
- `SCAN_LATENCY_BREACH` alert does not re-fire for at least 5 consecutive scans.

---

## Alert: API Health Degraded

### Trigger Condition

`GET /health` returns HTTP `503` with one or more components reporting `unhealthy`, or the
endpoint fails to respond within the probe timeout (default 5 s). This may be detected by a
load-balancer health probe, an uptime monitor, or the SLO monitor.

### Response Steps

1. **Confirm the degradation** manually:

   ```bash
   curl -s -o /dev/null -w "%{http_code}" http://localhost:8000/health
   # Expected: 200. If 503 or connection refused, continue below.
   ```

2. **Identify the unhealthy component** from the response body:

   ```bash
   curl -s http://localhost:8000/health | jq .components
   ```

3. **If `database` is unhealthy:**

   a. Confirm the database file exists and is readable:

   ```bash
   ls -lh data/guardrail.db
   sqlite3 data/guardrail.db "SELECT count(*) FROM scan_jobs;"
   ```

   b. If the file is missing or corrupt, proceed to the **Database Recovery** section below.

   c. If the file exists and is readable, check for file-permission issues:

   ```bash
   stat data/guardrail.db
   ```

   The process user must have read and write permission on the file.

4. **If `scanner` is unhealthy:**

   a. Attempt a manual scan to trigger a diagnostic traceback:

   ```bash
   curl -X POST http://localhost:8000/scans -F "file=@fixtures/sample_pass.tf"
   ```

   b. Check the API logs for `ImportError` or `AttributeError` — these indicate a broken rule
      class after a failed deployment. Roll back to the previous release.

5. **If `api` itself reports unhealthy** (rare, implies the health-check internal logic failed):

   a. Restart the API process:

   ```bash
   docker-compose restart api   # containerized
   # or kill and restart the uvicorn process for dev environments
   ```

   b. If restart does not resolve, check for port conflicts:

   ```bash
   ss -tlnp | grep 8000
   ```

6. **Confirm recovery** with two successive healthy probes:

   ```bash
   curl -s http://localhost:8000/health | jq .status
   # Should return "healthy" twice, 30 seconds apart
   ```

### Verification

- `GET /health` returns `200` with `status: healthy` and all three components healthy.
- SLO monitor confirms error rate has returned to baseline (< 1% of requests).
- No further `503` responses within a 5-minute observation window.

---

## Database Recovery

### Trigger Condition

The database file `data/guardrail.db` is missing, corrupted (sqlite3 returns errors), or the
API cannot open it due to permissions.

### Response Steps

1. **Stop the API** to prevent further write attempts against a potentially corrupted file:

   ```bash
   docker-compose stop api   # containerized
   # or CTRL+C / kill the uvicorn process
   ```

2. **Assess the damage:**

   ```bash
   sqlite3 data/guardrail.db "PRAGMA integrity_check;"
   ```

   - `ok` — file is intact; the issue is likely permissions (skip to step 5).
   - Any other output — the file is corrupted; proceed to step 3.
   - `No such file or directory` — the file is missing; proceed to step 4.

3. **Attempt repair** (corrupted file):

   ```bash
   sqlite3 data/guardrail.db ".recover" | sqlite3 data/guardrail_recovered.db
   sqlite3 data/guardrail_recovered.db "PRAGMA integrity_check;"
   ```

   If `integrity_check` returns `ok` on the recovered file:

   ```bash
   mv data/guardrail.db data/guardrail_corrupted_backup.db
   mv data/guardrail_recovered.db data/guardrail.db
   ```

   If recovery fails, proceed to step 4 (treat as missing file).

4. **Restore from backup** (missing or unrecoverable file):

   ```bash
   cp backup/guardrail_latest.db data/guardrail.db
   ```

   If no backup exists, create a fresh empty database. Scan history will be lost but the
   service will function normally:

   ```bash
   # The API will re-create the schema on startup via create_all()
   rm -f data/guardrail.db
   ```

5. **Fix permissions** if the file exists but is unreadable by the process user:

   ```bash
   chown <process-user>:<process-group> data/guardrail.db
   chmod 640 data/guardrail.db
   ```

6. **Restart the API:**

   ```bash
   docker-compose start api
   # or
   make dev
   ```

7. **Verify schema integrity** by running a full scan against a known fixture:

   ```bash
   curl -X POST http://localhost:8000/scans -F "file=@fixtures/sample_pass.tf"
   # Expect 201 with risk_score 0 and finding_count 0
   ```

### Verification

- `GET /health` returns `status: healthy` with `database: healthy`.
- `GET /scans` returns `200` (empty array or existing records).
- `POST /scans` with a fixture file returns `201` and a valid scan result.
- Set up automated SQLite backup if not already in place:

  ```bash
  # Cron example: daily backup at 02:00
  0 2 * * * cp /app/data/guardrail.db /app/backup/guardrail_$(date +\%Y\%m\%d).db
  ```
