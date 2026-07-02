import logging
from datetime import datetime
from typing import Optional
import requests

logger = logging.getLogger(__name__)

SCAN_LATENCY_SLO_P95_MS = 5000.0
API_ERROR_RATE_SLO = 0.01
HIGH_RISK_THRESHOLD = 80.0


class AlertManager:
    def __init__(self, webhook_url: Optional[str] = None) -> None:
        self.webhook_url = webhook_url

    def fire_alert(self, alert_name: str, severity: str, message: str, context: dict = None) -> bool:
        context = context or {}
        payload = {
            "alert_name": alert_name,
            "severity": severity,
            "message": message,
            "context": context,
            "timestamp": datetime.utcnow().isoformat(),
        }
        logger.warning("ALERT name=%s severity=%s message=%s", alert_name, severity, message)
        if self.webhook_url:
            try:
                resp = requests.post(self.webhook_url, json=payload, timeout=5)
                resp.raise_for_status()
                return True
            except Exception as exc:
                logger.error("Alert webhook failed: %s", exc)
                return False
        return True

    def check_scan_latency(self, duration_ms: float) -> None:
        if duration_ms > SCAN_LATENCY_SLO_P95_MS:
            self.fire_alert(
                "SCAN_LATENCY_BREACH", "WARNING",
                f"Scan took {duration_ms:.0f}ms, exceeding SLO of {SCAN_LATENCY_SLO_P95_MS:.0f}ms",
                {"duration_ms": duration_ms, "slo_ms": SCAN_LATENCY_SLO_P95_MS},
            )

    def check_high_risk_scan(self, risk_score: float, job_id: int) -> None:
        if risk_score >= HIGH_RISK_THRESHOLD:
            self.fire_alert(
                "HIGH_RISK_SCAN", "CRITICAL",
                f"Scan job {job_id} produced risk score {risk_score:.1f} >= threshold {HIGH_RISK_THRESHOLD}",
                {"job_id": job_id, "risk_score": risk_score},
            )
