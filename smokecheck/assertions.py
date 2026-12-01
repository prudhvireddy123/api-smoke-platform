from __future__ import annotations

from typing import Any

from jsonpath_ng.ext import parse

from smokecheck.config import AssertionConfig


def _compare(actual: Any, operator: str, expected: Any) -> bool:
    if operator == "equals":
        return actual == expected
    if operator == "not_equals":
        return actual != expected
    if operator == "contains":
        try:
            return expected in actual
        except TypeError:
            return False
    if operator == "greater_than":
        return actual > expected
    if operator == "less_than":
        return actual < expected
    if operator == "greater_than_or_equal":
        return actual >= expected
    if operator == "less_than_or_equal":
        return actual <= expected
    raise ValueError(f"Unsupported assertion operator: {operator}")


def evaluate_assertions(
    response_status: int,
    response_headers: dict[str, str],
    response_body: Any,
    response_time_ms: float,
    assertions: list[AssertionConfig],
) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []

    for assertion in assertions:
        kind = assertion.type
        passed = False
        actual: Any = None
        error: str | None = None

        try:
            if kind == "status_code":
                actual = response_status
                passed = actual == assertion.expected

            elif kind == "response_time":
                actual = response_time_ms
                op = assertion.operator or "less_than"
                passed = _compare(actual, op, assertion.expected)

            elif kind == "json_path":
                if response_body is None:
                    raise ValueError("Response body is not valid JSON")
                if not assertion.path:
                    raise ValueError("json_path assertion requires 'path'")
                matches = [match.value for match in parse(assertion.path).find(response_body)]
                actual = matches
                op = assertion.operator or "exists"
                if op == "exists":
                    passed = bool(matches)
                elif op == "not_exists":
                    passed = not matches
                else:
                    passed = any(_compare(value, op, assertion.expected) for value in matches)

            elif kind == "header":
                if not assertion.name:
                    raise ValueError("header assertion requires 'name'")
                actual = response_headers.get(assertion.name.lower())
                op = assertion.operator or "exists"
                if op == "exists":
                    passed = actual is not None
                elif op == "not_exists":
                    passed = actual is None
                else:
                    passed = actual is not None and _compare(actual, op, assertion.expected)

        except Exception as exc:
            error = str(exc)
            passed = False

        results.append({
            "type": kind,
            "path": assertion.path,
            "name": assertion.name,
            "operator": assertion.operator,
            "expected": assertion.expected,
            "actual": actual,
            "passed": passed,
            "error": error,
        })

    return results
