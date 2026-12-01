from __future__ import annotations

from pathlib import Path
from typing import Any, Literal
from urllib.parse import urlparse

import yaml
from pydantic import BaseModel, ConfigDict, Field, field_validator


HttpMethod = Literal["GET", "POST", "PUT", "PATCH", "DELETE"]


class AssertionConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    type: Literal["status_code", "response_time", "json_path", "header"]
    expected: Any = None
    operator: str | None = None
    path: str | None = None
    name: str | None = None


class TestCaseConfig(BaseModel):
    __test__ = False
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    method: HttpMethod
    endpoint: str = Field(min_length=1)
    headers: dict[str, str] = Field(default_factory=dict)
    query_params: dict[str, Any] = Field(default_factory=dict)
    payload: Any = None
    assertions: list[AssertionConfig] = Field(default_factory=list)
    enabled: bool = True

    @field_validator("endpoint")
    @classmethod
    def endpoint_must_be_relative(cls, value: str) -> str:
        if not value.startswith("/") or value.startswith("//"):
            raise ValueError("endpoint must be a relative path beginning with '/'")
        if urlparse(value).scheme or urlparse(value).netloc:
            raise ValueError("absolute URLs are not allowed in test endpoints")
        return value


class SuiteMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(min_length=1)
    description: str = ""
    timeout_seconds: float = Field(default=30, gt=0, le=300)
    max_concurrency: int = Field(default=10, ge=1, le=100)


class SuiteConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    suite: SuiteMetadata
    tests: list[TestCaseConfig] = Field(min_length=1)


class EnvironmentConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    base_url: str

    @field_validator("base_url")
    @classmethod
    def validate_base_url(cls, value: str) -> str:
        parsed = urlparse(value)
        if parsed.scheme not in {"http", "https"} or not parsed.netloc:
            raise ValueError("base_url must be an absolute http(s) URL")
        return value.rstrip("/")


class EnvironmentsFile(BaseModel):
    model_config = ConfigDict(extra="forbid")

    environments: dict[str, EnvironmentConfig]


def _read_yaml(path: str | Path) -> dict[str, Any]:
    file_path = Path(path)
    if not file_path.is_file():
        raise FileNotFoundError(f"Configuration file not found: {file_path}")
    with file_path.open("r", encoding="utf-8") as stream:
        data = yaml.safe_load(stream)
    if not isinstance(data, dict):
        raise ValueError(f"{file_path} must contain a YAML mapping")
    return data


def load_suite(path: str | Path) -> SuiteConfig:
    return SuiteConfig.model_validate(_read_yaml(path))


def load_environments(path: str | Path) -> EnvironmentsFile:
    return EnvironmentsFile.model_validate(_read_yaml(path))
