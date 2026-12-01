from smokecheck.assertions import evaluate_assertions
from smokecheck.config import AssertionConfig


def test_status_code_and_json_path_assertions():
    assertions = [
        AssertionConfig(type="status_code", expected=200),
        AssertionConfig(type="json_path", path="$.data.id", operator="equals", expected=7),
        AssertionConfig(type="json_path", path="$.missing", operator="not_exists"),
    ]
    results = evaluate_assertions(
        200, {}, {"data": {"id": 7}}, 12.5, assertions
    )
    assert all(item["passed"] for item in results)


def test_response_time_assertion_fails_when_slow():
    result = evaluate_assertions(
        200, {}, {}, 1500,
        [AssertionConfig(type="response_time", operator="less_than", expected=1000)]
    )
    assert result[0]["passed"] is False
