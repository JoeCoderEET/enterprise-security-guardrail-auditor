import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from api.middleware.logging import LoggingMiddleware
from api.routes.health import router as health_router
from api.routes.scans import router as scans_router
from db.database import init_db

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

app = FastAPI(
    title="Enterprise Security Guardrail Auditor API",
    version="0.1.0",
    description="REST API for scanning Terraform files against AWS security guardrails. Built with Claude Code.",
)

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])
app.add_middleware(LoggingMiddleware)

app.include_router(health_router)
app.include_router(scans_router)


@app.on_event("startup")
def startup():
    init_db()


@app.get("/")
def root():
    return {"message": "Enterprise Security Guardrail Auditor API", "docs": "/docs", "version": "0.1.0"}
