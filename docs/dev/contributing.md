# Contributing Guide

## Prerequisites

| Tool | Minimum Version | Purpose |
|------|----------------|---------|
| Python | 3.11 | Runtime and test execution |
| pip | 23.x | Dependency installation |
| Make | 3.81 | Task runner |
| Git | 2.x | Version control |

No Docker is required for local development. Docker Compose is available for integration
testing against a containerized stack (optional).

## Local Setup

Follow these five steps to get a fully working development environment:

1. **Clone and enter the repository.**

   ```bash
   git clone <repo-url>
   cd enterprise-security-guardrail-auditor
   ```

2. **Create and activate a virtual environment.**

   ```bash
   python -m venv .venv
   source .venv/bin/activate   # Windows: .venv\Scripts\activate
   ```

3. **Install all dependencies including development extras.**

   ```bash
   pip install -r requirements.txt
   ```

4. **Initialize the database and verify the API starts.**

   ```bash
   make dev
   ```

   The API will be available at `http://localhost:8000`. The interactive docs are at
   `http://localhost:8000/docs`.

5. **Run the full test suite to confirm a green baseline.**

   ```bash
   make test
   ```

   All tests must pass and coverage must be at or above 70% before your first commit.

## Make Targets

| Target | Description |
|--------|-------------|
| `make dev` | Start the FastAPI server with hot-reload via Uvicorn |
| `make dashboard` | Start the Streamlit dashboard on port 8501 |
| `make test` | Run the full pytest suite with coverage report |
| `make test-unit` | Run only unit tests (excludes integration tests) |
| `make lint` | Run ruff check across the entire codebase |
| `make format` | Run ruff format (auto-fix formatting issues) |
| `make clean` | Remove `__pycache__`, `.pytest_cache`, and `*.pyc` files |
| `make coverage` | Generate an HTML coverage report in `htmlcov/` |
| `make docker-up` | Start the full stack (API + dashboard) via Docker Compose |
| `make docker-down` | Stop and remove Docker Compose containers |

## How to Add a New Rule

Rules are the primary extension point of this project. The following steps are the only changes
needed to add a new security rule. You should never need to edit `engine.py`, `parser.py`, or any
existing rule file.

1. **Choose a rule ID** using the convention `TF-{SERVICE}-{NNN}` (e.g., `TF-EC2-001`).
   Check `scanner/rules/registry.py` to confirm the ID is not already in use.

2. **Create the rule file** at `scanner/rules/your_rule.py`. Use an existing rule as a template.

   ```python
   from scanner.rules.base import BaseRule, RuleFinding, Severity
   from scanner.parser import ParsedResource

   class YourRule(BaseRule):
       rule_id = "TF-EC2-001"
       name = "EC2 instance uses default security group"
       severity = Severity.HIGH
       supported_resource_types = ["aws_instance"]

       def check(self, resource: ParsedResource) -> list[RuleFinding]:
           findings = []
           # inspect resource.attributes and append RuleFinding objects
           return findings
   ```

3. **Implement `check()`**. Access Terraform block attributes via `resource.attributes` (a dict).
   Return an empty list when the resource passes the rule. Return one `RuleFinding` per violation.
   Each `RuleFinding` must include `rule_id`, `rule_name`, `severity`, `resource_type`,
   `resource_name`, `message`, and `remediation`.

4. **Register the rule** in `RuleRegistry.__init__` inside `scanner/rules/registry.py`:

   ```python
   from scanner.rules.your_rule import YourRule
   # ...
   self._rules: list[BaseRule] = [
       # ... existing rules ...
       YourRule(),
   ]
   ```

5. **Write unit tests** in `tests/test_rules/test_your_rule.py`. Every rule file must have a
   corresponding test file. At minimum, cover:
   - A resource that **passes** the rule (empty finding list returned).
   - A resource that **fails** the rule (correct finding returned with expected fields).
   - Edge cases specific to the rule (e.g., missing attribute, unexpected type).

   ```python
   from scanner.rules.your_rule import YourRule
   from scanner.parser import ParsedResource

   def test_passes_when_compliant():
       rule = YourRule()
       resource = ParsedResource(type="aws_instance", name="web", attributes={...})
       assert rule.check(resource) == []

   def test_fails_when_non_compliant():
       rule = YourRule()
       resource = ParsedResource(type="aws_instance", name="web", attributes={...})
       findings = rule.check(resource)
       assert len(findings) == 1
       assert findings[0].rule_id == "TF-EC2-001"
   ```

6. **Run the test suite** and confirm the new tests pass and coverage is still above 70%:

   ```bash
   make test
   ```

7. **Open a pull request** using the PR checklist below.

## Test Requirements

- **Minimum coverage: 70%.** Pull requests that lower coverage below this threshold will not be
  merged. Check your coverage with `make coverage` before pushing.
- Every new rule file must have a corresponding test file in `tests/test_rules/`.
- New API endpoints must have integration tests in `tests/test_api/`.
- Tests must be deterministic and must not depend on external services or network access.
- Use `pytest.fixture` for shared setup rather than duplicating resource construction in each
  test function.
- Tests that require a database use the in-memory SQLite fixture defined in
  `tests/conftest.py`; do not create a `data/` directory during testing.

## Code Style

This project uses **ruff** for both linting and formatting. Configuration lives in
`pyproject.toml` under the `[tool.ruff]` section.

- Run `make lint` before committing to check for violations.
- Run `make format` to auto-fix formatting issues.
- Do not disable ruff rules inline (`# noqa`) without a comment explaining the reason.
- Follow the existing import ordering: standard library, then third-party, then project-local.
- Type annotations are required on all public functions and class methods.
- Docstrings are required on all `BaseRule` subclasses; at minimum a one-line description of
  what the rule checks.

## Pull Request Checklist

Before requesting a review, confirm each of the following:

- [ ] `make lint` passes with no errors
- [ ] `make format` produces no diff
- [ ] `make test` passes; coverage is >= 70%
- [ ] New rule (if applicable) is registered in `RuleRegistry`
- [ ] New rule (if applicable) has a corresponding test file with pass and fail cases
- [ ] Any new environment variables are documented in `README.md` under **Configuration**
- [ ] ADR created (in `docs/dev/adr/`) if the PR introduces a significant architectural decision
- [ ] No secrets, credentials, or `.db` files are included in the commit
