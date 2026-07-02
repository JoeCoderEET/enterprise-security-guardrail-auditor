import os
import pytest
from scanner.engine import compute_risk_score, run_scan
from scanner.rules.base import Severity


def test_compute_risk_score_empty():
    assert compute_risk_score([]) == 0.0


def test_compute_risk_score_capped():
    class MockFinding:
        def __init__(self, sev):
            self.severity = sev
    findings = [MockFinding(Severity.CRITICAL.value)] * 10
    assert compute_risk_score(findings) == 100.0


def test_run_scan_vulnerable(vulnerable_tf, set_test_db):
    from db.database import SessionLocal
    from db.models import ScanJob
    with SessionLocal() as session:
        job = ScanJob(filename="vulnerable.tf", status="running")
        session.add(job)
        session.commit()
        job_id = job.id
    content = open(vulnerable_tf, "rb").read()
    result = run_scan(job_id, vulnerable_tf, content)
    assert result.risk_score > 0
    assert result.finding_count > 0


def test_run_scan_clean(clean_tf, set_test_db):
    content = open(clean_tf, "rb").read()
    # Need a ScanJob record first
    from db.database import SessionLocal
    from db.models import ScanJob
    with SessionLocal() as session:
        job = ScanJob(filename="clean.tf", status="running")
        session.add(job)
        session.commit()
        job_id = job.id
    result = run_scan(job_id, clean_tf, content)
    assert result.finding_count == 0
    assert result.risk_score == 0.0
