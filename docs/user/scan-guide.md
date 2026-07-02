# Scan Guide

## Supported File Types

Only `.tf` (Terraform HCL2) files are currently supported. The scanner parses HCL2 resource blocks and evaluates them against the 8 built-in security rules. CloudFormation YAML and CDK TypeScript/Python are on the roadmap but not available in v0.1.

Attempting to upload a non-`.tf` file will result in a validation error before the scan starts.

## Finding Your Terraform Files

Terraform root modules are typically found in one of these directories:

| Directory | Common Usage |
|-----------|-------------|
| `terraform/` | Dedicated Terraform workspace |
| `infra/` | General infrastructure-as-code |
| `infrastructure/` | Longer form of the above |
| `iac/` | Abbreviation for infrastructure-as-code |
| `modules/` | Reusable Terraform modules |
| `environments/` | Per-environment configs (e.g., `environments/prod/`) |

To list all Terraform files in a repository from its root:

```bash
find . -name "*.tf" | sort
```

For large monorepos, scan each root module separately rather than combining files. This gives you a more accurate per-module risk score and clearer remediation targets.

## Understanding Scan Status

Each scan transitions through the following states:

| Status | Meaning |
|--------|---------|
| `pending` | Job has been created and queued but has not started yet |
| `running` | The scanner is actively parsing the file and evaluating rules |
| `complete` | Scan finished successfully; results are available |
| `failed` | The scan did not complete — see the error detail in the results panel |

The most common cause of a `failed` status is a file that is not valid HCL2 — for example, a file with syntax errors or a file that is not Terraform at all (such as a `.tfvars` or `.tfstate` file). Validate your file with `terraform validate` before uploading if you are unsure.

## Risk Score Scale

The overall risk score is calculated from the weighted severity of all findings in the file. A file with no triggering resource types will score 0, which is expected and correct.

| Score | Label | Meaning | Recommended Action |
|-------|-------|---------|-------------------|
| 0–29 | LOW | No significant findings or only low-weight issues | Review LOW findings at next sprint planning |
| 30–59 | MEDIUM | Notable risks present | Fix within the current sprint before merging to main |
| 60–79 | HIGH | Serious risks identified | Fix before the next deployment to any non-dev environment |
| 80–100 | CRITICAL | Critical exposures detected | Stop deployment immediately; fix and re-scan before proceeding |

The score is deterministic — the same file will always produce the same score. There is no sampling or randomness in the evaluation.

## Tips for Accurate Scans

- **Scan root modules, not leaf files.** Files that only contain `variable`, `locals`, or `provider` blocks will produce 0 findings because there are no resource blocks for the rules to evaluate. This is expected, not a bug.

- **One module at a time.** Scanning a combined or flattened file from multiple modules can inflate scores or obscure which module owns a finding. Keep scans aligned to your deployment units.

- **Use realistic values.** The scanner reads literal values from your HCL. If a security group's `cidr_blocks` is set to a variable reference (e.g., `var.allowed_cidr`) rather than a literal string, the rule may not trigger even if the variable resolves to `0.0.0.0/0` at runtime. Scan the rendered plan output (convert to HCL) for the most accurate results.

- **A score of 0 on a config-only file is expected.** The 8 rules target specific resource types: `aws_s3_bucket`, `aws_security_group`, `aws_db_instance`, `aws_iam_policy`, and `aws_alb_listener`. If none of those resource types appear in your file, the score will be 0.

- **Re-scan after remediating.** After applying fixes (either via Terraform or AWS CLI), upload the updated file to confirm the score has dropped and no new findings were introduced.
