# API Reference

Base URL: `http://localhost:8000`

Interactive documentation (Swagger UI): `http://localhost:8000/docs`
ReDoc: `http://localhost:8000/redoc`

All request and response bodies use `application/json`. Timestamps are ISO 8601 UTC strings.
Scan IDs are UUIDs.

---

## GET /

**Description:** Root endpoint. Returns a welcome message confirming the service is reachable.

**Request:** No parameters.

**Response `200 OK`:**

```json
{
  "message": "Enterprise Security Guardrail Auditor",
  "version": "1.0.0",
  "docs": "/docs"
}
```

**Example:**

```bash
curl http://localhost:8000/
```

---

## GET /health

**Description:** Health check endpoint. Returns component-level status for the API, database,
and scanner. Intended for load-balancer probes and SLO monitoring.

**Request:** No parameters.

**Response `200 OK` (healthy):**

```json
{
  "status": "healthy",
  "uptime_seconds": 3742.1,
  "components": {
    "api": "healthy",
    "database": "healthy",
    "scanner": "healthy"
  }
}
```

**Response `503 Service Unavailable` (degraded):**

```json
{
  "status": "degraded",
  "uptime_seconds": 120.4,
  "components": {
    "api": "healthy",
    "database": "unhealthy",
    "scanner": "healthy"
  }
}
```

**Error Codes:**

| Code | Condition |
|------|-----------|
| `200` | All components healthy |
| `503` | One or more components unhealthy |

**Example:**

```bash
curl http://localhost:8000/health
```

---

## POST /scans

**Description:** Submit a Terraform (`.tf`) file for security scanning. The scan runs
synchronously; the response includes the complete result including risk score and findings.

**Request:** `multipart/form-data`

| Field | Type | Required | Description |
|-------|------|----------|-------------|
| `file` | file | Yes | A `.tf` Terraform configuration file |

**Response `201 Created`:**

```json
{
  "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "filename": "main.tf",
  "status": "complete",
  "risk_score": 75,
  "risk_label": "HIGH",
  "finding_count": 4,
  "created_at": "2026-07-01T14:23:11.000Z",
  "completed_at": "2026-07-01T14:23:11.218Z"
}
```

**Risk Label Mapping:**

| Score Range | Label |
|-------------|-------|
| 0–24 | `LOW` |
| 25–49 | `MEDIUM` |
| 50–79 | `HIGH` |
| 80–100 | `CRITICAL` |

**Error Codes:**

| Code | Condition |
|------|-----------|
| `201` | Scan completed successfully |
| `400` | No file uploaded, or file is not a `.tf` file |
| `422` | Request validation error (malformed multipart body) |
| `500` | Scanner internal error (HCL parse failure, DB write failure) |

**Example:**

```bash
curl -X POST http://localhost:8000/scans \
  -F "file=@/path/to/main.tf"
```

---

## GET /scans

**Description:** List all scan jobs, ordered by `created_at` descending (most recent first).

**Request:** No parameters.

**Response `200 OK`:**

```json
[
  {
    "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
    "filename": "main.tf",
    "status": "complete",
    "risk_score": 75,
    "risk_label": "HIGH",
    "finding_count": 4,
    "created_at": "2026-07-01T14:23:11.000Z",
    "completed_at": "2026-07-01T14:23:11.218Z"
  },
  {
    "id": "9b1deb4d-3b7d-4bad-9bdd-2b0d7b3dcb6d",
    "filename": "rds.tf",
    "status": "complete",
    "risk_score": 20,
    "risk_label": "LOW",
    "finding_count": 1,
    "created_at": "2026-07-01T13:10:05.000Z",
    "completed_at": "2026-07-01T13:10:05.091Z"
  }
]
```

Returns an empty array `[]` when no scans exist.

**Error Codes:**

| Code | Condition |
|------|-----------|
| `200` | Success (may be empty array) |
| `500` | Database read failure |

**Example:**

```bash
curl http://localhost:8000/scans
```

---

## GET /scans/{id}

**Description:** Retrieve a single scan job and all its findings by scan ID.

**Path Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `id` | UUID string | The scan job ID returned by `POST /scans` |

**Response `200 OK`:**

```json
{
  "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
  "filename": "main.tf",
  "status": "complete",
  "risk_score": 75,
  "risk_label": "HIGH",
  "finding_count": 4,
  "created_at": "2026-07-01T14:23:11.000Z",
  "completed_at": "2026-07-01T14:23:11.218Z",
  "findings": [
    {
      "id": "7c9e6679-7425-40de-944b-e07fc1f90ae7",
      "rule_id": "TF-S3-001",
      "rule_name": "S3 bucket has public ACL",
      "severity": "CRITICAL",
      "resource_type": "aws_s3_bucket",
      "resource_name": "my_bucket",
      "message": "S3 bucket 'my_bucket' has a public ACL set to 'public-read'.",
      "remediation": "Set the bucket ACL to 'private' or use bucket policies with explicit deny."
    }
  ]
}
```

**Error Codes:**

| Code | Condition |
|------|-----------|
| `200` | Scan found and returned |
| `404` | No scan with the given ID exists |
| `422` | `id` is not a valid UUID |

**Example:**

```bash
curl http://localhost:8000/scans/3fa85f64-5717-4562-b3fc-2c963f66afa6
```

---

## GET /scans/{id}/export

**Description:** Export the scan results as a JSON file download. The response uses
`Content-Disposition: attachment` so browsers will prompt a file save. Useful for attaching
scan results to tickets or audit records.

**Path Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `id` | UUID string | The scan job ID |

**Response `200 OK`:**

- Content-Type: `application/json`
- Content-Disposition: `attachment; filename="scan_{id}.json"`
- Body: identical to `GET /scans/{id}` response schema

**Error Codes:**

| Code | Condition |
|------|-----------|
| `200` | Export file returned |
| `404` | No scan with the given ID exists |
| `422` | `id` is not a valid UUID |

**Example:**

```bash
# Download to file
curl -OJ http://localhost:8000/scans/3fa85f64-5717-4562-b3fc-2c963f66afa6/export

# Pipe to jq for inspection
curl -s http://localhost:8000/scans/3fa85f64-5717-4562-b3fc-2c963f66afa6/export | jq .
```

---

## DELETE /scans/{id}

**Description:** Permanently delete a scan job and all its associated findings from the
database. This action is irreversible.

**Path Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `id` | UUID string | The scan job ID to delete |

**Response `200 OK`:**

```json
{
  "message": "Scan 3fa85f64-5717-4562-b3fc-2c963f66afa6 deleted successfully"
}
```

**Error Codes:**

| Code | Condition |
|------|-----------|
| `200` | Scan and findings deleted |
| `404` | No scan with the given ID exists |
| `422` | `id` is not a valid UUID |

**Example:**

```bash
curl -X DELETE http://localhost:8000/scans/3fa85f64-5717-4562-b3fc-2c963f66afa6
```

---

## Common Error Response Format

All error responses follow this structure:

```json
{
  "detail": "Human-readable error description"
}
```

For validation errors (`422`), the `detail` field is an array of Pydantic validation error
objects with `loc`, `msg`, and `type` fields.

## Correlation IDs

Every response includes an `X-Correlation-ID` header containing a UUID. This ID is logged
server-side alongside the request duration. Include this value when reporting issues or
searching logs.

```
X-Correlation-ID: a1b2c3d4-e5f6-7890-abcd-ef1234567890
X-Duration-Ms: 18
```
