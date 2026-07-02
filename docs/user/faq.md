# Frequently Asked Questions

---

**Q: Can I scan CloudFormation YAML files?**

A: Not in v0.1. CloudFormation support is on the roadmap. For now, the scanner only parses Terraform HCL2. If your team uses CloudFormation, the most practical path is to convert your templates to Terraform using tooling such as `cf2tf` before scanning. CDK support (which can synthesize to Terraform via CDKTF) is also planned for a future release.

---

**Q: Will the tool automatically fix my infrastructure?**

A: No. The auditor generates the exact AWS CLI commands needed to remediate each finding, but you apply them yourself. Auto-remediation is intentionally out of scope — infrastructure changes must go through your organization's change management and peer-review process. Running automated fixes without a change record creates audit trail gaps and can cause unintended outages. Use the provided commands as inputs to your standard change workflow.

---

**Q: Does my Terraform code get sent to any external service?**

A: No. All processing is fully local. The scanner runs on your machine, the results are stored in a local SQLite file at `data/auditor.db`, and no network requests are made to any external server at any point during a scan. The tool does not phone home, send telemetry, or require any AWS credentials to operate. You can confirm this by running it in an air-gapped environment — it works identically.

---

**Q: How do I add a custom security rule?**

A: See `docs/dev/contributing.md` for the full walkthrough. The short version: subclass `BaseRule` in `scanner/rules/`, implement the `check(resources)` method to return a list of `Finding` objects, and register your class in `RuleRegistry`. A typical new rule is 30–50 lines of Python. The existing rules in `scanner/rules/` are the best reference — `ssh_open_cidr.py` is a good starting point for network-based rules and `iam_admin_policy.py` for policy-based rules.

---

**Q: What's the difference between HIGH and CRITICAL severity?**

A: CRITICAL means an attacker can cause harm immediately, without any further conditions being met. For example, a public S3 bucket (`S3_PUBLIC_ACL`) means data is already exposed — no additional exploit is required. CRITICAL risks should be treated as active incidents.

HIGH means there is serious risk under a specific attack scenario that requires an additional step to exploit. For example, an unencrypted RDS instance (`UNENCRYPTED_RDS`) is at risk if the storage media or a snapshot is accessed outside AWS — but that access is not automatic. HIGH risks warrant urgent action but are not yet active breaches.

---

**Q: Can I run this in CI/CD?**

A: Yes. The REST API is designed for headless use. Add a scan step to your pipeline using `curl`:

```bash
# Submit a scan
SCAN_ID=$(curl -s -X POST http://localhost:8000/scans \
  -F file=@terraform/main.tf | jq -r '.id')

# Poll until complete
until [ "$(curl -s http://localhost:8000/scans/$SCAN_ID | jq -r '.status')" = "complete" ]; do
  sleep 1
done

# Fail the pipeline if score exceeds threshold
SCORE=$(curl -s http://localhost:8000/scans/$SCAN_ID | jq -r '.risk_score')
if [ "$SCORE" -ge 60 ]; then
  echo "Security scan failed: risk score $SCORE exceeds threshold of 60"
  exit 1
fi
```

Run the API server as a sidecar container alongside your CI runner, or start it as a background service in your pipeline's setup step.

---

**Q: How do I export findings for my security team?**

A: There are two ways:

1. **API export:** Send a `GET` request to `/scans/{id}/export` to download a CSV of all findings for that scan. Replace `{id}` with the numeric scan ID shown in the dashboard URL or returned by the POST response:
   ```bash
   curl -o findings.csv http://localhost:8000/scans/SCAN_ID/export
   ```

2. **Dashboard export:** On the scan results page, click the **Export** button in the top-right corner of the findings table. This downloads the same CSV directly from your browser.

The CSV includes all columns: `rule_id`, `severity`, `resource`, `description`, and `remediation`. It can be imported directly into Jira, ServiceNow, or any ticketing system that accepts CSV uploads.

---

**Q: My scan shows 0 findings on a large Terraform codebase — is that right?**

A: Possibly, yes. The 8 rules only trigger on specific resource types:

| Resource Type | Rules That Check It |
|---------------|---------------------|
| `aws_s3_bucket` | `S3_PUBLIC_ACL`, `S3_NO_VERSIONING` |
| `aws_security_group` | `SSH_OPEN_CIDR`, `RDP_OPEN_CIDR` |
| `aws_db_instance` | `UNENCRYPTED_RDS`, `PUBLIC_RDS` |
| `aws_iam_policy` | `IAM_ADMIN_POLICY` |
| `aws_alb_listener` | `HTTP_ONLY_ALB` |

If your Terraform file contains only networking modules, DNS records, CloudFront distributions, Lambda functions, or other resource types not in this list, 0 findings is the correct and expected result. Use `grep -n "^resource" your_file.tf` to confirm which resource types are present. If you expect a finding and are not seeing one, check whether the relevant attribute is set to a variable reference rather than a literal value — the scanner reads literal values only in v0.1.
