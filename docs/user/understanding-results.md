# Understanding Results

## Severity Levels

Every finding is assigned one of four severity levels. Use the response time targets below as a baseline; adjust them to match your organization's change management SLAs.

| Severity | Response Time Target | Real-World Impact |
|----------|---------------------|-------------------|
| CRITICAL | Immediate — before next deployment | Direct data breach or account takeover is possible right now, without further conditions |
| HIGH | Within 24 hours | Significant exposure; a breach is likely under a targeted attack scenario |
| MEDIUM | Within the current sprint | Non-trivial risk; fix before the next production release |
| LOW | Scheduled backlog | Best-practice gap with low direct risk; acceptable to defer with a tracked ticket |

A single CRITICAL finding is sufficient to push a file's overall risk score into the 80–100 band, regardless of how many LOW or MEDIUM findings accompany it.

## Rule Reference

The auditor evaluates 8 rules on every scan. The table below describes what each rule detects and why it matters.

| Rule ID | Severity | What It Detects | Why It Matters |
|---------|----------|----------------|----------------|
| `S3_PUBLIC_ACL` | CRITICAL | `aws_s3_bucket` with `acl = "public-read"` or `acl = "public-read-write"` | All objects in the bucket are immediately readable (or writable) by anyone on the internet. No authentication required. |
| `S3_NO_VERSIONING` | MEDIUM | `aws_s3_bucket` without `versioning { enabled = true }` | Accidental deletion or overwrite of an object is unrecoverable. Versioning is required for point-in-time restores. |
| `SSH_OPEN_CIDR` | CRITICAL | `aws_security_group` ingress rule allowing port 22 from `0.0.0.0/0` or `::/0` | Exposes every instance in the group to brute-force SSH attacks and any unpatched SSH exploit from any IP on the internet. |
| `RDP_OPEN_CIDR` | CRITICAL | `aws_security_group` ingress rule allowing port 3389 from `0.0.0.0/0` or `::/0` | Remote Desktop exposed to the public internet; exploitable by BlueKeep-class vulnerabilities and credential stuffing. |
| `UNENCRYPTED_RDS` | HIGH | `aws_db_instance` with `storage_encrypted = false` | Database storage is not encrypted at rest; if the underlying EBS volume or a snapshot is accessed outside AWS, data is readable in plaintext. |
| `PUBLIC_RDS` | HIGH | `aws_db_instance` with `publicly_accessible = true` | The database port (e.g., 5432, 3306) is reachable from the public internet, bypassing VPC isolation entirely. |
| `IAM_ADMIN_POLICY` | CRITICAL | `aws_iam_policy` with `Action = "*"` and `Resource = "*"` | Any principal holding this policy has full control over every AWS service and resource in the account. A single credential compromise equals full account takeover. |
| `HTTP_ONLY_ALB` | MEDIUM | `aws_alb_listener` on port 80 with no HTTPS redirect action | Traffic between clients and the load balancer travels in plaintext, making it susceptible to interception on the network path. |

## Reading the Dashboard

### Risk Score Metric

The large number at the top of the results panel is the overall risk score (0–100). The background color reflects the band:

- Green (0–29): LOW
- Yellow (30–59): MEDIUM
- Orange (60–79): HIGH
- Red (80–100): CRITICAL

The score is shown alongside the file name and the timestamp of the scan so you can track how scores change over time on the History page.

### Severity Donut Chart

The donut chart breaks down findings by severity. Hover over a segment to see the count for that severity. This is useful for quickly understanding whether a high score is driven by one CRITICAL issue or a broad cluster of MEDIUM issues — the remediation priority differs.

### Findings Table

Each row in the findings table represents one rule violation. The columns are:

| Column | Contents |
|--------|----------|
| Rule ID | The short identifier for the rule (e.g., `SSH_OPEN_CIDR`) |
| Severity | CRITICAL / HIGH / MEDIUM / LOW, color-coded |
| Resource | The Terraform resource block name where the violation was found (e.g., `aws_security_group.web`) |
| Description | Plain-English explanation of what is misconfigured |
| Remediation | AWS CLI command you can copy and run to fix the issue in a live environment |

Click any row to expand it and see the full remediation command with all flags. The resource name in the Remediation column uses placeholder values in UPPER_CASE — substitute your actual resource identifiers before running. For Terraform-native fixes, see the [Remediation Guide](remediation-guide.md).

### History Page

The History page lists all previous scans with their file name, scan date, risk score, and finding count. Click any row to re-open the full results for that scan. Scans are stored in the local SQLite database at `data/auditor.db` and persist across application restarts.
