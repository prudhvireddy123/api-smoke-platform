import pytest
from pydantic import ValidationError

from smokecheck.config import TestCaseConfig


def test_rejects_absolute_endpoint():
    with pytest.raises(ValidationError):
        TestCaseConfig(name="bad", method="GET", endpoint="https://evil.example/path")


def test_accepts_relative_endpoint():
    case = TestCaseConfig(name="ok", method="GET", endpoint="/health")
    assert case.endpoint == "/health"
