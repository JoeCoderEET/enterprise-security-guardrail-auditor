# ADR-0003: Plugin Rule Engine Design

**Status:** Accepted
**Date:** 2026-07-01

## Context

Security rules for Terraform configurations evolve continuously: new AWS services introduce new
attack surfaces, compliance frameworks publish updated controls, and internal security teams
add organization-specific requirements. The rule set for this tool must be extensible without
requiring changes to the core parsing or scoring logic.

Design options evaluated:

1. **Monolithic function** — a single `check_all_rules(resources)` function with if/elif branches
   for each rule.
2. **Data-driven rules** — rules expressed as JSON/YAML policy files interpreted at runtime.
3. **Plugin class hierarchy (chosen)** — abstract `BaseRule` with one subclass per rule,
   collected by a `RuleRegistry`.

## Decision

Abstract `BaseRule` class with a `check(resource: ParsedResource) -> list[RuleFinding]` method,
collected and invoked by a `RuleRegistry` singleton.

### Structure

```
scanner/
  rules/
    base.py               # BaseRule ABC, RuleFinding dataclass
    registry.py           # RuleRegistry — holds and invokes all active rules
    s3_public_acl.py      # TF-S3-001
    s3_versioning.py      # TF-S3-002
    sg_unrestricted.py    # TF-SG-001
    sg_ssh_open.py        # TF-SG-002
    iam_wildcard.py       # TF-IAM-001
    iam_no_mfa.py         # TF-IAM-002
    rds_public.py         # TF-RDS-001
    rds_no_backup.py      # TF-RDS-002
```

### BaseRule interface

```python
class BaseRule(ABC):
    rule_id: str                          # e.g. "TF-S3-001"
    name: str                             # Human-readable
    severity: Severity                    # LOW / MEDIUM / HIGH / CRITICAL
    supported_resource_types: list[str]   # e.g. ["aws_s3_bucket"]

    @abstractmethod
    def check(self, resource: ParsedResource) -> list[RuleFinding]: ...
```

### RuleRegistry invocation

```python
registry = RuleRegistry()
findings = registry.run_all(resources)   # runs each rule against applicable resources only
```

## Consequences

### Positive

- **Open/closed principle** — extend the rule set by adding new files; never edit `engine.py`,
  `parser.py`, or any existing rule file.
- **Independent testability** — each rule can be unit-tested in isolation by constructing a
  minimal `ParsedResource` fixture and asserting on the returned `list[RuleFinding]`.
- **Selective execution** — `RuleRegistry` skips rules whose `supported_resource_types` do not
  match the current resource, avoiding false positives and unnecessary computation.
- **Consistent metadata** — `rule_id`, `severity`, and `remediation` fields are enforced by the
  ABC contract; no rule can be merged without them.
- **Discoverability** — all active rules are enumerated in `RuleRegistry.__init__`. A new
  engineer can find every rule by reading one file.

### Negative

- **O(rules × resources) execution** — every rule is evaluated against every applicable resource.
  For typical Terraform files this is negligible (< 1 ms per resource). Very large generated
  Terraform plans (tens of thousands of resources) could be slow; a resource-type index would
  address this if needed.
- **Manual registration** — each new rule must be imported and instantiated in
  `RuleRegistry.__init__`. Automatic discovery via `importlib` was considered but rejected to
  keep the active rule set explicit and auditable.

### Adding a New Rule (Reference)

1. Create `scanner/rules/your_rule.py` with a class subclassing `BaseRule`.
2. Set `rule_id`, `name`, `severity`, `supported_resource_types`.
3. Implement `check()` returning `list[RuleFinding]`.
4. Import and instantiate the class in `RuleRegistry.__init__`.
5. Add a fixture and tests in `tests/test_rules/test_your_rule.py`.
6. Verify `make test` passes and coverage remains above 70%.

See `docs/dev/contributing.md` for the full step-by-step guide.
