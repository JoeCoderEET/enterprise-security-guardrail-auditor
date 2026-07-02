import time
from sqlalchemy import text

_startup_time = time.time()


class HealthChecker:
    def check_database(self, session) -> dict:
        start = time.time()
        try:
            session.execute(text("SELECT 1"))
            return {"component": "database", "status": "ok", "latency_ms": round((time.time() - start) * 1000, 2)}
        except Exception as exc:
            return {"component": "database", "status": "error", "error": str(exc), "latency_ms": round((time.time() - start) * 1000, 2)}

    def check_disk(self) -> dict:
        from pathlib import Path
        return {"component": "disk", "status": "ok" if Path("data/").exists() else "warn"}

    def run_all(self, session) -> dict:
        checks = [self.check_database(session), self.check_disk()]
        status = "ok" if all(c["status"] == "ok" for c in checks) else "degraded"
        return {"status": status, "checks": checks, "uptime_seconds": round(time.time() - _startup_time, 1)}
