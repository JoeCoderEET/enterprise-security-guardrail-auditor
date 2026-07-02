import hashlib
import logging
from dataclasses import dataclass
from pathlib import Path

from db.database import SessionLocal
from db.models import ScanJob, Finding
from scanner.parser import parse_terraform_file
from scanner.rules.base import SEVERITY_WEIGHTS, Severity
from scanner.rules.registry import RuleRegistry

logger = logging.getLogger(__name__)


@dataclass
class ScanResult:
    job_id: int
    risk_score: float
    finding_count: int
    findings_by_severity: dict[str, int]


def compute_risk_score(findings: list) -> float:
    total = sum(SEVERITY_WEIGHTS.get(Severity(f.severity), 0) for f in findings)
    return min(100.0, float(total))


def run_scan(job_id: int, file_path: str | Path, file_content: bytes) -> ScanResult:
    log = logger.getChild(f"job_{job_id}")
    file_hash = hashlib.sha256(file_content).hexdigest()
    registry = RuleRegistry()
    resources = parse_terraform_file(file_path)

    raw_findings = []
    for resource in resources:
        for rule in registry.get_applicable(resource.resource_type):
            raw_findings.extend(rule.check(resource.resource_type, resource.resource_name, resource.config))

    with SessionLocal() as session:
        try:
            for f in raw_findings:
                session.add(Finding(
                    job_id=job_id,
                    rule_id=f.rule_id,
                    severity=f.severity.value,
                    resource_type=f.resource_type,
                    resource_name=f.resource_name,
                    description=f.description,
                    remediation_cmd=f.remediation_cmd,
                ))

            risk_score = compute_risk_score(raw_findings)
            counts: dict[str, int] = {}
            for f in raw_findings:
                counts[f.severity.value] = counts.get(f.severity.value, 0) + 1

            job = session.get(ScanJob, job_id)
            job.status = "complete"
            job.risk_score = risk_score
            job.finding_count = len(raw_findings)
            job.file_hash = file_hash
            session.commit()

            log.info("scan_complete findings=%d risk_score=%.1f", len(raw_findings), risk_score)
            return ScanResult(job_id=job_id, risk_score=risk_score,
                              finding_count=len(raw_findings), findings_by_severity=counts)
        except Exception:
            session.rollback()
            job = session.get(ScanJob, job_id)
            if job:
                job.status = "failed"
                session.commit()
            raise
