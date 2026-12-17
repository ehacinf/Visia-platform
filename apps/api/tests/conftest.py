import os
os.environ["VISIA_DATABASE_URL"]="sqlite:///./visia-test.db"
os.environ["VISIA_SECRET_KEY"]="test-secret-key"

import pytest
from fastapi.testclient import TestClient
from app.db.base import Base
from app.db.session import engine
from app.main import app
from app.seed import seed

@pytest.fixture(scope="session",autouse=True)
def database():
    Base.metadata.drop_all(engine); Base.metadata.create_all(engine); seed()
    yield
    Base.metadata.drop_all(engine)

@pytest.fixture()
def client(): return TestClient(app,raise_server_exceptions=True)

@pytest.fixture()
def admin(client):
    response=client.post("/api/v1/auth/login",json={"email":"admin@demo.visia","password":"VisiaDemo2026!"}); assert response.status_code==200
    token=response.json()["access_token"]; me=client.get("/api/v1/auth/me",headers={"Authorization":f"Bearer {token}"}).json(); org=me["memberships"][0]["organization"]["id"]
    return {"Authorization":f"Bearer {token}","X-Organization-Id":org}

