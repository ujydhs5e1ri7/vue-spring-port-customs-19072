"""Shared pytest fixtures for Maritime Port Customs-Clearance verification."""

from __future__ import annotations

import os

import pytest
from db_probes import DbProbes
from http_client import ApiClient


@pytest.fixture(scope="session")
def frontend_url() -> str:
    return os.environ.get("FRONTEND_BASE_URL", "http://frontend").rstrip("/")


@pytest.fixture(scope="session")
def backend_url() -> str:
    return os.environ.get("BACKEND_BASE_URL", "http://backend:8080").rstrip("/")


@pytest.fixture(scope="session")
def api(backend_url: str) -> ApiClient:
    return ApiClient(backend_url)


@pytest.fixture(scope="session")
def db() -> DbProbes:
    return DbProbes()
