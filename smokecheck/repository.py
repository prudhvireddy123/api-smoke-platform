from sqlalchemy import desc, select
from sqlalchemy.orm import Session, selectinload
from smokecheck.models import SuiteRun, TestResult

def persist_run(session: Session, environment: str, config_version: str, data: dict) -> int:
    run = SuiteRun(suite_name=data["suite_name"], environment=environment,
        config_version=config_version, status=data["status"], total_tests=data["total_tests"],
        passed_tests=data["passed_tests"], failed_tests=data["failed_tests"],
        started_at=data["started_at"], completed_at=data["completed_at"], duration_ms=data["duration_ms"])
    run.results = [TestResult(**row) for row in data["results"]]
    session.add(run); session.flush()
    return run.id

def recent_runs(session: Session, limit: int = 20):
    return list(session.scalars(select(SuiteRun).order_by(desc(SuiteRun.started_at)).limit(limit)))

def get_run(session: Session, run_id: int):
    return session.scalar(select(SuiteRun).options(selectinload(SuiteRun.results)).where(SuiteRun.id == run_id))
