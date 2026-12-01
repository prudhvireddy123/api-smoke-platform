from __future__ import annotations

import asyncio
import hashlib
import json
import time
from datetime import datetime, timezone
from typing import Any

import httpx

from smokecheck.assertions import evaluate_assertions
from smokecheck.config import SuiteConfig, TestCaseConfig


def _json_or_text(response: httpx.Response) -> Any:
    try:
        return response.json()
    except (ValueError, json.JSONDecodeError):
        return {"_raw_text": response.text[:20000]}


async def _execute_one(
    client: httpx.AsyncClient,
    base_url: str,
    case: TestCaseConfig,
    timeout_seconds: float,
    semaphore: asyncio.Semaphore,
) -> dict[str, Any]:
    started_at = datetime.now(timezone.utc)
    started = time.perf_counter()
    url = f"{base_url}{case.endpoint}"
    request_details = {
        "url": url,
        "method": case.method,
        "headers": {k: ("[REDACTED]" if "authorization" in k.lower() or "token" in k.lower() else v)
                    for k, v in case.headers.items()},
        "query_params": case.query_params,
        "payload": case.payload,
    }

    async with semaphore:
        try:
            response = await client.request(
                method=case.method,
                url=url,
                headers=case.headers,
                params=case.query_params,
                json=case.payload,
                timeout=timeout_seconds,
            )
            elapsed_ms = (time.perf_counter() - started) * 1000
            body = _json_or_text(response)
            header_map = {k.lower(): v for k, v in response.headers.items()}
            assertion_results = evaluate_assertions(
                response.status_code, header_map, body, elapsed_ms, case.assertions
            )
            failures = [item for item in assertion_results if not item["passed"]]
            status = "PASSED" if not failures else "FAILED"
            error_message = None if not failures else f"{len(failures)} assertion(s) failed"
            http_status = response.status_code

        except (httpx.HTTPError, TimeoutError) as exc:
            elapsed_ms = (time.perf_counter() - started) * 1000
            body = None
            assertion_results = []
            status = "FAILED"
            error_message = f"{type(exc).__name__}: {exc}"
            http_status = None

    completed_at = datetime.now(timezone.utc)
    return {
        "test_name": case.name,
        "method": case.method,
        "endpoint": case.endpoint,
        "status": status,
        "http_status_code": http_status,
        "response_time_ms": round(elapsed_ms, 2),
        "request_details": request_details,
        "response_body": body,
        "assertion_results": assertion_results,
        "error_message": error_message,
        "started_at": started_at,
        "completed_at": completed_at,
    }


async def execute_suite(
    suite: SuiteConfig,
    base_url: str,
    *,
    verify_tls: bool = True,
) -> dict[str, Any]:
    started_at = datetime.now(timezone.utc)
    start = time.perf_counter()
    enabled_cases = [case for case in suite.tests if case.enabled]
    semaphore = asyncio.Semaphore(suite.suite.max_concurrency)

    limits = httpx.Limits(
        max_connections=suite.suite.max_concurrency,
        max_keepalive_connections=suite.suite.max_concurrency,
    )
    async with httpx.AsyncClient(
        verify=verify_tls,
        follow_redirects=False,
        limits=limits,
    ) as client:
        tasks = [
            _execute_one(client, base_url, case, suite.suite.timeout_seconds, semaphore)
            for case in enabled_cases
        ]
        results = await asyncio.gather(*tasks)

    duration_ms = round((time.perf_counter() - start) * 1000, 2)
    passed = sum(1 for result in results if result["status"] == "PASSED")
    failed = len(results) - passed
    return {
        "suite_name": suite.suite.name,
        "started_at": started_at,
        "completed_at": datetime.now(timezone.utc),
        "duration_ms": duration_ms,
        "total_tests": len(results),
        "passed_tests": passed,
        "failed_tests": failed,
        "status": "PASSED" if failed == 0 else "FAILED",
        "results": results,
    }


def config_fingerprint(suite: SuiteConfig) -> str:
    serialized = suite.model_dump_json()
    return hashlib.sha256(serialized.encode("utf-8")).hexdigest()
