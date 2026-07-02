# Getting Started

## What Is This Tool?

Enterprise Security Guardrail Auditor scans your Terraform `.tf` files against 8 AWS security rules and produces a 0–100 risk score with specific AWS CLI remediation commands for every finding. It runs fully locally — no cloud account required, no data leaves your machine.

## Prerequisites

- Python 3.11 or higher
- pip (bundled with Python)
- Git
- Optional: Docker & Docker Compose (for the containerized path)

## Quick Start — Local (5 steps)

1. Clone the repository:
   ```bash
   git clone https://github.com/JoeCoderEET/enterprise-security-guardrail-auditor.git
   ```

2. Enter the project directory:
   ```bash
   cd enterprise-security-guardrail-auditor
   ```

3. Install dependencies:
   ```bash
   make install
   ```

4. Initialize the local database:
   ```bash
   make db-init
   ```

5. Open two terminals and start both services:
   - Terminal 1 (API server):
     ```bash
     make dev-api
     ```
   - Terminal 2 (Dashboard):
     ```bash
     make dev-dashboard
     ```

6. Open your browser to [http://localhost:8501](http://localhost:8501)

## Quick Start — Docker

If you have Docker and Docker Compose installed, you can bring up the entire stack with a single command:

```bash
docker-compose up -d
```

Then open [http://localhost:8501](http://localhost:8501). The API is available at [http://localhost:8000](http://localhost:8000).

To stop all services:

```bash
docker-compose down
```

## Your First Scan

1. **Navigate to the Scan page.** In the left sidebar of the dashboard, click **New Scan**.

2. **Upload a Terraform file.** Click **Browse files** and select any `.tf` file from your infrastructure repository (for example, from your `infra/` or `terraform/` directory). A sample fixture file is included at `fixtures/sample.tf` if you want to try the tool before using your own code.

3. **Run the scan.** Click the **Run Scan** button. The status indicator will show `pending`, then `running`, then `complete` — this typically takes under two seconds for most files.

4. **Read the risk score.** The large colored metric at the top of the results shows your overall score from 0 to 100. Green indicates LOW risk, yellow MEDIUM, orange HIGH, and red CRITICAL.

5. **Review findings.** Expand any row in the findings table to see the specific resource name, a plain-English description of the issue, and a copy-pasteable AWS CLI remediation command.

For a detailed explanation of each finding and how to act on it, see the [Scan Guide](scan-guide.md) and [Remediation Guide](remediation-guide.md).
