from datetime import datetime
from enum import Enum
from typing import Optional
from pydantic import BaseModel, ConfigDict, model_validator


class RiskLabel(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


def _risk_label(score: Optional[float]) -> RiskLabel:
    if score is None or score < 30:
        return RiskLabel.LOW
    if score < 60:
        return RiskLabel.MEDIUM
    if score < 80:
        return RiskLabel.HIGH
    return RiskLabel.CRITICAL


class FindingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    job_id: int
    rule_id: str
    severity: str
    resource_type: str
    resource_name: str
    description: str
    remediation_cmd: Optional[str] = None
    line_number: Optional[int] = None


class ScanJobOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    filename: str
    submitted_at: datetime
    status: str
    risk_score: Optional[float] = None
    finding_count: int = 0
    risk_label: RiskLabel = RiskLabel.LOW

    @model_validator(mode="after")
    def set_risk_label(self) -> "ScanJobOut":
        self.risk_label = _risk_label(self.risk_score)
        return self


class ScanDetailOut(ScanJobOut):
    findings: list[FindingOut] = []
    findings_by_severity: dict[str, int] = {}


class ScanListOut(BaseModel):
    jobs: list[ScanJobOut]
    total: int
