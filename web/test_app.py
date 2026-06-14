import os
import tempfile
import pytest
from pathlib import Path

os.environ["POS_DATA_DIR"] = tempfile.mkdtemp(prefix="mini_pos_test_")

from app import app, initialize_database, DATA_DIR


@pytest.fixture(scope="module")
def test_client():
    initialize_database()
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client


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
