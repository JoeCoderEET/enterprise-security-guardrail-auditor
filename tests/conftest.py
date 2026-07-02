import os
import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

FIXTURES_DIR = Path(__file__).parent.parent / "fixtures"


@pytest.fixture(autouse=True)
def set_test_db(tmp_path, monkeypatch):
    db_path = tmp_path / "test.db"
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{db_path}")
    from db import database
    from sqlalchemy import create_engine
    from sqlalchemy.orm import sessionmaker
    test_engine = create_engine(f"sqlite:///{db_path}", connect_args={"check_same_thread": False})
    test_session_local = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)
    database.engine = test_engine
    database.SessionLocal = test_session_local
    # scanner/engine.py imports SessionLocal directly — patch it there too
    import scanner.engine as _scan_engine
    _scan_engine.SessionLocal = test_session_local
    from db.database import init_db
    init_db()
    yield


@pytest.fixture
def client(set_test_db):
    from api.main import app
    with TestClient(app) as c:
        yield c


@pytest.fixture
def vulnerable_tf():
    return str(FIXTURES_DIR / "vulnerable.tf")


@pytest.fixture
def clean_tf():
    return str(FIXTURES_DIR / "clean.tf")
