import os
import tempfile
import pytest
from pathlib import Path

os.environ["POS_DATA_DIR"] = tempfile.mkdtemp(prefix="mini_pos_test_")

from app import app, initialize_database, DATA_DIR, gather_company_status


@pytest.fixture(scope="module")
def test_client():
    initialize_database()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


def login_admin(client):
    return client.post(
        "/login", data={"username": "admin", "password": "admin123"}
    )


def test_health_endpoint(test_client):
    response = test_client.get("/health")
    assert response.status_code == 200
    assert response.json == {"status": "healthy"}


def test_login_page_loads(test_client):
    response = test_client.get("/login")
    assert response.status_code == 200
    assert b"Login" in response.data


def test_database_created():
    assert (DATA_DIR / "pos.db").exists()


def test_gather_company_status_shape(test_client):
    status = gather_company_status()
    assert set(status) >= {
        "generated_at",
        "system",
        "business",
        "sales_trend",
        "departments",
        "activity",
    }
    assert len(status["sales_trend"]) == 7
    assert status["system"]["database"] is True
    assert status["system"]["tables_ok"] is True
    assert "revenue_total" in status["business"]
    assert len(status["departments"]) == 5


def test_command_center_requires_login(test_client):
    response = test_client.get("/command-center")
    assert response.status_code == 302


def test_command_center_loads_when_authenticated(test_client):
    login_admin(test_client)
    response = test_client.get("/command-center")
    assert response.status_code == 200
    assert b"Command Center" in response.data
    test_client.get("/logout")


def test_command_center_has_auto_refresh(test_client):
    login_admin(test_client)
    response = test_client.get("/command-center")
    body = response.data
    # Auto-refresh control + polling script targeting the JSON API must be present.
    assert b'id="cc-auto"' in body
    assert b"/api/company-status" in body
    assert b"setInterval" in body
    test_client.get("/logout")


def test_api_company_status_requires_auth():
    with app.test_client() as fresh:
        response = fresh.get("/api/company-status")
        assert response.status_code == 401


def test_api_company_status_returns_json(test_client):
    login_admin(test_client)
    response = test_client.get("/api/company-status")
    assert response.status_code == 200
    data = response.json
    assert "system" in data and "business" in data
    assert len(data["sales_trend"]) == 7
    test_client.get("/logout")
