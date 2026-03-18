import pytest
from decimal import Decimal

from fastapi.testclient import TestClient

from order_service.adapters.web.app import app, get_use_case
from order_service.adapters.persistence.sqlalchemy_orders import SqlAlchemyOrderRepository
from order_service.application.use_cases.create_order import CreateOrderUseCase


import os


@pytest.fixture(scope="module")
def test_client() -> TestClient:
    db_file = "./test_e2e.db"
    repo = SqlAlchemyOrderRepository(database_url=f"sqlite:///{db_file}")
    use_case = CreateOrderUseCase(save_order_port=repo)

    app.dependency_overrides[get_use_case] = lambda: use_case
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()

    if os.path.exists(db_file):
        os.remove(db_file)


def test_create_order_201(test_client: TestClient) -> None:
    client = test_client

    resp = client.post(
        "/api/v1/orders",
        headers={"X-User-Id": "user-1"},
        json={
            "merchant_id": "merchant-1",
            "items": [
                {"dish_id": "dish-1", "dish_name": "Rice", "quantity": 2, "price": "10.00"},
            ],
            "delivery_info": {
                "recipient_name": "Zhang San",
                "recipient_phone": "13800138000",
                "address": "Somewhere",
            },
            "remark": "no spicy",
        },
    )

    assert resp.status_code == 201
    payload = resp.json()
    assert payload["code"] == 0
    assert payload["message"] == "订单创建成功"
    assert payload["data"]["status"] == "PENDING_PAYMENT"
    assert Decimal(payload["data"]["pricing"]["items_total"]) == Decimal("20.00")


def test_create_order_missing_user_header_401(test_client: TestClient) -> None:
    client = test_client
    resp = client.post(
        "/api/v1/orders",
        json={
            "merchant_id": "merchant-1",
            "items": [{"dish_id": "dish-1", "dish_name": "Rice", "quantity": 1, "price": "1.00"}],
            "delivery_info": {
                "recipient_name": "Zhang San",
                "recipient_phone": "13800138000",
                "address": "Somewhere",
            },
        },
    )
    assert resp.status_code == 401


def test_create_order_domain_error_400(test_client: TestClient) -> None:
    client = test_client
    resp = client.post(
        "/api/v1/orders",
        headers={"X-User-Id": "user-1"},
        json={
            "merchant_id": "merchant-1",
            "items": [{"dish_id": "dish-1", "dish_name": "Rice", "quantity": 1, "price": "1.00"}],
            "delivery_info": {
                "recipient_name": "Zhang San",
                "recipient_phone": "not-a-phone",
                "address": "Somewhere",
            },
        },
    )
    assert resp.status_code == 400
    payload = resp.json()
    assert payload["code"] == 400
    assert payload["data"] is None
