import logging
import time
import uuid
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

logger = logging.getLogger("api.access")


class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        correlation_id = str(uuid.uuid4())
        start = time.time()
        response = await call_next(request)
        duration_ms = round((time.time() - start) * 1000, 2)
        logger.info(
            "method=%s path=%s status=%d duration_ms=%.2f correlation_id=%s",
            request.method, request.url.path, response.status_code, duration_ms, correlation_id,
        )
        response.headers["X-Correlation-ID"] = correlation_id
        return response
