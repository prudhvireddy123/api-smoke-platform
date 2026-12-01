import asyncio
from pathlib import Path
import typer
from rich.console import Console
from rich.table import Table
from smokecheck.config import load_environments, load_suite
from smokecheck.db import initialize_database, session_scope
from smokecheck.repository import get_run, persist_run, recent_runs
from smokecheck.runner import config_fingerprint, execute_suite

app = typer.Typer(help="Run YAML-defined API smoke tests")
console = Console()

@app.command()
def run(config: Path = typer.Option(..., "--config", "-c", exists=True, readable=True),
        environment: str = typer.Option(..., "--environment", "-e"),
        environments: Path = typer.Option(Path("examples/environments.yaml"), "--environments"),
        dry_run: bool = typer.Option(False, "--dry-run"),
        insecure: bool = typer.Option(False, "--insecure")):
    """Execute enabled API tests concurrently and persist results."""
    try:
        suite, envs = load_suite(config), load_environments(environments)
        if environment not in envs.environments:
            raise ValueError(f"Unknown environment '{environment}'. Available: {', '.join(envs.environments)}")
        base_url = envs.environments[environment].base_url
        if dry_run:
            t = Table(title=f"Dry run: {suite.suite.name} ({environment})")
            for c in ("Test", "Method", "URL"): t.add_column(c)
            for case in suite.tests:
                if case.enabled: t.add_row(case.name, case.method, base_url + case.endpoint)
            console.print(t); raise typer.Exit(0)
        data = asyncio.run(execute_suite(suite, base_url, verify_tls=not insecure))
        initialize_database()
        with session_scope() as s: run_id = persist_run(s, environment, config_fingerprint(suite), data)
        t = Table(title=f"Smoke test run #{run_id}: {suite.suite.name} ({environment})")
        for c in ("Test", "Method", "HTTP", "Latency", "Result"): t.add_column(c)
        for r in data["results"]:
            t.add_row(r["test_name"], r["method"], str(r["http_status_code"] or "-"), f'{r["response_time_ms"]:.2f} ms',
                      "[green]PASSED[/green]" if r["status"] == "PASSED" else "[red]FAILED[/red]")
        console.print(t); console.print(f"Overall: {data['passed_tests']} passed, {data['failed_tests']} failed")
        if data["failed_tests"]: raise typer.Exit(1)
    except typer.Exit: raise
    except Exception as exc:
        console.print(f"[red]Error: {exc}[/red]"); raise typer.Exit(2)

@app.command()
def history(limit: int = typer.Option(20, min=1, max=200)):
    """Show recent suite executions."""
    initialize_database()
    with session_scope() as s:
        t = Table(title="Recent suite runs")
        for c in ("Run", "Suite", "Environment", "Status", "Passed / Total", "Started"): t.add_column(c)
        for r in recent_runs(s, limit): t.add_row(str(r.id), r.suite_name, r.environment, r.status, f"{r.passed_tests}/{r.total_tests}", r.started_at.isoformat())
        console.print(t)

@app.command()
def show(run_id: int):
    """Show API test results for a suite run."""
    initialize_database()
    with session_scope() as s:
        r = get_run(s, run_id)
        if r is None: raise typer.BadParameter(f"Run {run_id} not found")
        console.print(f"Run #{r.id}: {r.suite_name} / {r.environment} / {r.status}")
        for x in r.results:
            console.print(f"{x.status} {x.method} {x.endpoint} HTTP={x.http_status_code} {x.response_time_ms}ms")
            if x.error_message: console.print(f"  {x.error_message}")

if __name__ == "__main__": app()
