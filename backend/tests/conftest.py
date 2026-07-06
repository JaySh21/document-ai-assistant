"""Shared pytest fixtures for the backend test suite."""

import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

# Make `app` and `main` importable when pytest is run from the backend/ directory.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from main import app  # noqa: E402


@pytest.fixture(scope="module")
def client():
    """A TestClient instance shared across tests in a module."""
    with TestClient(app) as c:
        yield c


@pytest.fixture
def sample_txt_file(tmp_path):
    """Create a small temporary .txt file to use in upload tests."""
    file_path = tmp_path / "sample.txt"
    file_path.write_text(
        "This is a sample document about renewable energy.\n"
        "Solar panels convert sunlight into electricity using photovoltaic cells.\n"
        "Wind turbines generate power from moving air.\n"
        "Both are considered clean, renewable sources of energy.\n"
    )
    return file_path
