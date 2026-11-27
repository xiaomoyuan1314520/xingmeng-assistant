import os
import sys
from pathlib import Path

# 确保 backend 目录在 sys.path，并让测试使用独立数据库（不污染 star_dream.db）
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ["DATABASE_URL"] = "sqlite:///./test.db"

import pytest
from fastapi.testclient import TestClient

from app import models  # noqa: F401
from app.database import Base, SessionLocal, engine
from app.main import app
from app.routers import auth


@pytest.fixture(scope="session", autouse=True)
def setup_db():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture(autouse=True)
def clean_state():
    yield
    db = SessionLocal()
    try:
        db.query(models.ConstellationRecord).delete()
        db.query(models.DreamRecord).delete()
        db.query(models.User).delete()
        db.commit()
    finally:
        db.close()
    auth._failures.clear()


@pytest.fixture
def client():
    with TestClient(app) as c:
        yield c
