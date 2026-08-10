"""Test configuration — initializes in-memory SQLite for each test session."""

import sys
import os

# Ensure carecoord package is importable from tests/
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import pytest
from app.services import storage


@pytest.fixture(autouse=True, scope="session")
def init_test_db(tmp_path_factory):
    """Use a temp directory for the test DB so tests don't pollute the repo."""
    db_dir = tmp_path_factory.mktemp("db")
    import app.services.storage as _s
    _s.DB_PATH = db_dir / "carecoord_test.db"
    _s.init_db()
