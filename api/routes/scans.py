import csv
import io
import os
import tempfile
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from db.database import get_db
from db.models import ScanJob, Finding
from scanner.engine import run_scan
from api.schemas.scan import ScanJobOut, ScanDetailOut, ScanListOut, FindingOut

router = APIRouter(prefix="/scans", tags=["scans"])


@router.post("", response_model=ScanJobOut)
def create_scan(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not file.filename.endswith(".tf"):
        raise HTTPException(status_code=400, detail="Only .tf files are supported")

    content = file.file.read()
    job = ScanJob(filename=file.filename, status="running")
    db.add(job)
    db.commit()
    db.refresh(job)

    tmp = tempfile.NamedTemporaryFile(suffix=".tf", delete=False)
    try:
        tmp.write(content)
        tmp.close()
        run_scan(job.id, tmp.name, content)
        db.refresh(job)
    except Exception as exc:
        job.status = "failed"
        db.commit()
        raise HTTPException(status_code=500, detail=str(exc))
    finally:
        os.unlink(tmp.name)

    return ScanJobOut.model_validate(job)


@router.get("", response_model=ScanListOut)
def list_scans(limit: int = 50, offset: int = 0, db: Session = Depends(get_db)):
    jobs = db.query(ScanJob).order_by(ScanJob.submitted_at.desc()).offset(offset).limit(limit).all()
    total = db.query(ScanJob).count()
    return ScanListOut(jobs=[ScanJobOut.model_validate(j) for j in jobs], total=total)


@router.get("/{job_id}", response_model=ScanDetailOut)
def get_scan(job_id: int, db: Session = Depends(get_db)):
    job = db.get(ScanJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Scan not found")
    findings = db.query(Finding).filter(Finding.job_id == job_id).all()
    counts: dict[str, int] = {}
    for f in findings:
        counts[f.severity] = counts.get(f.severity, 0) + 1
    result = ScanDetailOut.model_validate(job)
    result.findings = [FindingOut.model_validate(f) for f in findings]
    result.findings_by_severity = counts
    return result


@router.get("/{job_id}/export")
def export_scan(job_id: int, db: Session = Depends(get_db)):
    job = db.get(ScanJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Scan not found")
    findings = db.query(Finding).filter(Finding.job_id == job_id).all()
    output = io.StringIO()
    writer = csv.writer(output)
    writer.writerow(["rule_id", "severity", "resource_type", "resource_name", "description", "remediation_cmd"])
    for f in findings:
        writer.writerow([f.rule_id, f.severity, f.resource_type, f.resource_name, f.description, f.remediation_cmd or ""])
    output.seek(0)
    return StreamingResponse(
        iter([output.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename=scan_{job_id}_findings.csv"},
    )


@router.delete("/{job_id}", status_code=204)
def delete_scan(job_id: int, db: Session = Depends(get_db)):
    job = db.get(ScanJob, job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Scan not found")
    db.delete(job)
    db.commit()
