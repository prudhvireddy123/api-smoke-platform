import os
from datetime import datetime
from typing import Any
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, ConfigDict
from sqlalchemy import desc, select
from sqlalchemy.orm import selectinload
from smokecheck.db import initialize_database, session_scope
from smokecheck.models import SuiteRun, TestResult

load_dotenv()
app = FastAPI(title="API Smoke Platform", version="0.2.0", description="Read-only smoke test results API")
origins = [v.strip() for v in os.getenv("CORS_ORIGINS", "http://localhost:5173").split(",") if v.strip()]
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_credentials=True, allow_methods=["GET"], allow_headers=["*"])

@app.on_event("startup")
def startup(): initialize_database()

class ResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int; test_name: str; method: str; endpoint: str; status: str
    http_status_code: int | None; response_time_ms: float | None
    request_details: dict[str, Any]; response_body: Any | None
    assertion_results: list[dict[str, Any]]; error_message: str | None
    started_at: datetime; completed_at: datetime

class RunOut(BaseModel):
    id: int; suite_name: str; environment: str; config_version: str; status: str
    total_tests: int; passed_tests: int; failed_tests: int
    started_at: datetime; completed_at: datetime; duration_ms: float
    results: list[ResultOut] = []

def serialize_run(r: SuiteRun, include_results=False):
    d = {k: getattr(r, k) for k in ("id", "suite_name", "environment", "config_version", "status", "total_tests", "passed_tests", "failed_tests", "started_at", "completed_at", "duration_ms")}
    if include_results: d["results"] = [ResultOut.model_validate(x).model_dump(mode="json") for x in r.results]
    return d

@app.get("/health")
def health(): return {"status": "ok"}

@app.get("/api/suites")
def suites(environment: str | None = None):
    with session_scope() as s:
        q = select(SuiteRun).order_by(desc(SuiteRun.started_at))
        if environment: q = q.where(SuiteRun.environment == environment)
        rows = list(s.scalars(q)); latest = {}
        for r in rows: latest.setdefault((r.suite_name, r.environment), r)
        return [{"suite_name": r.suite_name, "environment": r.environment, "status": r.status,
            "total_tests": r.total_tests, "passed_tests": r.passed_tests, "failed_tests": r.failed_tests,
            "started_at": r.started_at, "duration_ms": r.duration_ms} for r in latest.values()]

@app.get("/api/suites/{suite_name}/runs")
def suite_runs(suite_name: str, environment: str, limit: int = Query(20, ge=1, le=200)):
    with session_scope() as s:
        q = select(SuiteRun).where(SuiteRun.suite_name == suite_name, SuiteRun.environment == environment).order_by(desc(SuiteRun.started_at)).limit(limit)
        return [serialize_run(r) for r in s.scalars(q)]

@app.get("/api/runs/{run_id}", response_model=RunOut)
def run_detail(run_id: int):
    with session_scope() as s:
        r = s.scalar(select(SuiteRun).options(selectinload(SuiteRun.results)).where(SuiteRun.id == run_id))
        if r is None: raise HTTPException(404, "Run not found")
        return serialize_run(r, True)

@app.get("/api/runs/{run_id}/results", response_model=list[ResultOut])
def run_results(run_id: int):
    with session_scope() as s:
        if s.get(SuiteRun, run_id) is None: raise HTTPException(404, "Run not found")
        return list(s.scalars(select(TestResult).where(TestResult.suite_run_id == run_id).order_by(TestResult.id)))
