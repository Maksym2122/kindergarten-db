
from decimal import Decimal

from sqlalchemy import text

from app.database import engine


def child_body(
    group_id=4,
    birth_date="2022-06-01",
    last_name="Тестенко"
):
    return {
        "last_name": last_name,
        "first_name": "Ян",
        "birth_date": birth_date,
        "gender": "ч",
        "group_id": group_id,
        "enrollment_date": "2026-12-01"
    }


# 1. Вхід з неправильним паролем

def test_wrong_password(client):
    response = client.post(
        "/api/auth/token",
        data={
            "username": "admin",
            "password": "wrong_password"
        }
    )

    assert response.status_code == 401


# 2. Запит без токена

def test_children_without_token(client):
    response = client.get("/api/children")

    assert response.status_code == 401


# 3. Дані поточного користувача

def test_auth_me(client, educator):
    response = client.get(
        "/api/auth/me",
        headers=educator
    )

    assert response.status_code == 200
    assert response.json()["role"] == "вихователь"


# 4. Заповненість груп

def test_group_occupancy(client, admin):
    response = client.get(
        "/api/groups/occupancy",
        headers=admin
    )

    assert response.status_code == 200

    groups = response.json()

    assert len(groups) == 6

    for group in groups:
        assert (
            group["children_count"] + group["free_places"]
            == group["capacity"]
        )


# 5. Фільтрація дітей за групою

def test_children_filter(client, admin):
    response = client.get(
        "/api/children",
        params={"group_id": 1},
        headers=admin
    )

    assert response.status_code == 200

    children = response.json()

    assert len(children) > 0

    assert all(
        c["group_id"] == 1
        for c in children
    )


# 6. Пошук дітей

def test_children_search(client, admin):
    response = client.get(
        "/api/children",
        params={"search": "Шевч"},
        headers=admin
    )

    assert response.status_code == 200

    children = response.json()

    assert len(children) > 0

    for child in children:
        name = (
            child["last_name"] + " " + child["first_name"]
        ).lower()

        assert "шевч" in name


# 7. Неіснуюча дитина

def test_child_not_found(client, admin):
    response = client.get(
        "/api/children/99999",
        headers=admin
    )

    assert response.status_code == 404


# 8. Зарахування дитини до групи

def test_create_child(client, admin):
    response = client.post(
        "/api/children",
        json=child_body(
            group_id=4,
            last_name="Тестова"
        ),
        headers=admin
    )

    assert response.status_code == 201
    assert response.json()["group_id"] == 4


# 9. Невідповідність віковій категорії

def test_create_child_wrong_age(client, admin):
    response = client.post(
        "/api/children",
        json=child_body(
            group_id=5,
            birth_date="2024-03-01"
        ),
        headers=admin
    )

    assert response.status_code == 409
    assert "Вік дитини" in response.json()["detail"]


# 10. Переповнення групи

def test_create_child_group_full(client, admin):
    # у групі «Сонечко» 13 дітей з 15 місць:
    # третя дитина не поміститься

    codes = []

    for i in range(3):
        body = {
            "last_name": f"Тестенко{i}",
            "first_name": "Ян",
            "birth_date": "2024-06-01",
            "gender": "ч",
            "group_id": 1,
            "enrollment_date": "2026-12-01"
        }

        codes.append(
            client.post(
                "/api/children",
                json=body,
                headers=admin
            ).status_code
        )

    assert codes == [201, 201, 409]


# 11. Валідація вхідних даних

def test_child_validation(client, admin):
    body = {
        "last_name": "А",
        "first_name": "Ян",
        "birth_date": "2099-01-01",
        "gender": "x",
        "group_id": 1
    }

    response = client.post(
        "/api/children",
        json=body,
        headers=admin
    )

    assert response.status_code == 422

    fields = {
        error["loc"][-1]
        for error in response.json()["detail"]
    }

    assert {
        "last_name",
        "birth_date",
        "gender"
    }.issubset(fields)


# 12. Заборона зарахування вихователем

def test_create_child_forbidden(client, educator):
    response = client.post(
        "/api/children",
        json=child_body(),
        headers=educator
    )

    assert response.status_code == 403


# 13. Повторне збереження відмітки

def test_attendance_upsert(client, admin):
    body = {
        "day": "2026-12-01",
        "marks": [
            {
                "child_id": 1,
                "status": "присутній",
                "note": None
            }
        ]
    }

    response = client.post(
        "/api/attendance",
        json=body,
        headers=admin
    )

    assert response.status_code == 200

    body["marks"][0]["status"] = "хворіє"
    body["marks"][0]["note"] = "довідка"

    response = client.post(
        "/api/attendance",
        json=body,
        headers=admin
    )

    assert response.status_code == 200
    assert response.json()[0]["status"] == "хворіє"

    with engine.connect() as conn:
        count = conn.execute(text("""
            SELECT COUNT(*)
            FROM attendance
            WHERE child_id = 1
              AND day = DATE '2026-12-01'
        """)).scalar_one()

    assert count == 1


# 14. Заборона відмітки у вихідний

def test_attendance_weekend(client, admin):
    response = client.post(
        "/api/attendance",
        json={
            "day": "2026-12-05",
            "marks": [
                {
                    "child_id": 1,
                    "status": "присутній"
                }
            ]
        },
        headers=admin
    )

    assert response.status_code == 409


# 15. Місячна відвідуваність

def test_attendance_summary(client, admin):
    response = client.get(
        "/api/attendance/summary",
        params={
            "period": "2026-10-01",
            "child_id": 30
        },
        headers=admin
    )

    assert response.status_code == 200

    row = response.json()[0]

    assert row["total_days"] == 21

    assert (
        row["present_days"]
        + row["sick_days"]
        + row["absent_days"]
        == 21
    )


# 16. Розрахунок плати за харчування

def test_monthly_fee(client, admin):
    summary = client.get(
        "/api/attendance/summary",
        params={
            "period": "2026-10-01",
            "child_id": 30
        },
        headers=admin
    )

    assert summary.status_code == 200

    present_days = summary.json()[0]["present_days"]

    response = client.get(
        "/api/payments/fee/30",
        params={"period": "2026-10-01"},
        headers=admin
    )

    assert response.status_code == 200

    amount = Decimal(str(response.json()["amount"]))

    assert amount == present_days * Decimal("57.00")


# 17. Перелік боржників

def test_debts(client, accountant):
    response = client.get(
        "/api/payments/debts",
        params={"period": "2026-11-01"},
        headers=accountant
    )

    assert response.status_code == 200

    debts = response.json()

    assert len(debts) > 0

    assert all(
        Decimal(str(row["debt"])) > 0
        for row in debts
    )


# 18. Погашення найменшого боргу

def test_payment_removes_debt(client, accountant):
    response = client.get(
        "/api/payments/debts",
        params={"period": "2026-11-01"},
        headers=accountant
    )

    assert response.status_code == 200

    debts = response.json()

    smallest = min(
        debts,
        key=lambda row: Decimal(str(row["debt"]))
    )

    child_id = smallest["child_id"]

    response = client.post(
        "/api/payments",
        json={
            "child_id": child_id,
            "period": "2026-11-20",
            "amount": str(smallest["debt"]),
            "method": "готівка"
        },
        headers=accountant
    )

    assert response.status_code == 201
    assert response.json()["period"] == "2026-11-01"

    response = client.get(
        "/api/payments/debts",
        params={"period": "2026-11-01"},
        headers=accountant
    )

    assert response.status_code == 200

    assert all(
        row["child_id"] != child_id
        for row in response.json()
    )


# 19. Заборона перегляду боргів вихователем

def test_debts_forbidden(client, educator):
    response = client.get(
        "/api/payments/debts",
        params={"period": "2026-11-01"},
        headers=educator
    )

    assert response.status_code == 403


# 20. Службовий маршрут

def test_health(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
