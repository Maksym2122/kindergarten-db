
import os

import pytest

from sqlalchemy.engine import make_url


os.environ["DATABASE_URL"] = (
    "postgresql+psycopg2://postgres:postgres"
    "@localhost:5432/kindergarten_test"
)

from fastapi.testclient import TestClient
from sqlalchemy import text

from app.main import app
from app.database import engine


@pytest.fixture(scope="session")
def client():
    with TestClient(app) as test_client:
        yield test_client


def get_token(client, login, password):
    response = client.post(
        "/api/auth/token",
        data={
            "username": login,
            "password": password
        }
    )

    assert response.status_code == 200

    token = response.json()["access_token"]

    return {"Authorization": f"Bearer {token}"}


@pytest.fixture(scope="session")
def admin(client):
    return get_token(
        client, "admin", "Admin2026!"
    )


@pytest.fixture(scope="session")
def educator(client):
    return get_token(
        client, "kyrylenko", "Vyhovatel1"
    )


@pytest.fixture(scope="session")
def accountant(client):
    return get_token(
        client, "buh_belyaieva", "Buh2026"
    )


@pytest.fixture(scope="session", autouse=True)
def cleanup():
    if make_url(str(engine.url)).database != "kindergarten_test":
        pytest.exit("Тести потребують базу kindergarten_test")

    with engine.connect() as conn:
        max_payment_id = conn.execute(text("""
            SELECT COALESCE(MAX(id), 0)
            FROM payments
        """)).scalar_one()

    yield

    with engine.begin() as conn:
        conn.execute(text("""
            DELETE FROM attendance
            WHERE day = DATE '2026-12-01'
        """))

        conn.execute(
            text("""
                DELETE FROM payments
                WHERE id > :max_id
            """),
            {"max_id": max_payment_id}
        )

        conn.execute(text("""
            DELETE FROM children
            WHERE last_name LIKE 'Тест%'
        """))

        conn.execute(text("""
            DELETE FROM parents
            WHERE last_name LIKE 'Тест%'
        """))

    engine.dispose()
