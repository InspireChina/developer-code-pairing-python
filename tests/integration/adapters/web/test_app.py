import pytest
from datetime import datetime, timezone
from decimal import Decimal
from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from order_service.adapters.web.app import app, get_use_case
from order_service.application.use_cases.create_order import CreateOrderResult
from order_service.domain.common.errors import DomainError


@pytest.fixture
def mock_use_case() -> MagicMock:
    return MagicMock()


@pytest.fixture
def test_client(mock_use_case: MagicMock) -> TestClient:
    app.dependency_overrides[get_use_case] = lambda: mock_use_case
    with TestClient(app) as client:
        yield client
    app.dependency_overrides.clear()


def test_create_order_success_integration(
    test_client: TestClient, mock_use_case: MagicMock
) -> None:
    # Arrange
    mock_result = CreateOrderResult(
        order_id="test-order-id-123",
        order_number="ORDERNUMBER123",
        status="PENDING_PAYMENT",
        pricing=CreateOrderResult.PricingDto(
            items_total=Decimal("13.50"),
            packaging_fee=Decimal("1.00"),
            delivery_fee=Decimal("3.00"),
            final_amount=Decimal("17.50"),
        ),
        created_at=datetime(2024, 1, 1, 12, 0, 0, tzinfo=timezone.utc),
    )
    mock_use_case.handle.return_value = mock_result

    # Act
    resp = test_client.post(
        "/api/v1/orders",
        headers={"X-User-Id": "user-123"},
        json={
            "merchant_id": "merchant-123",
            "items": [
                {"dish_id": "dish-1", "dish_name": "Rice", "quantity": 1, "price": "13.50"},
            ],
            "delivery_info": {
                "recipient_name": "Zhang San",
                "recipient_phone": "13800138000",
                "address": "Somewhere Test",
            },
        },
    )

    # Assert
    assert resp.status_code == 201
    payload = resp.json()
    assert payload["code"] == 0
    assert payload["message"] == "订单创建成功"
    assert payload["data"]["order_id"] == "test-order-id-123"
    assert payload["data"]["pricing"]["final_amount"] == "17.50"

    # Verify the use case was called
    mock_use_case.handle.assert_called_once()
    captured_command = mock_use_case.handle.call_args[0][0]
    assert captured_command.user_id == "user-123"
    assert captured_command.merchant_id == "merchant-123"
    assert len(captured_command.items) == 1
    assert captured_command.items[0].dish_id == "dish-1"


def test_create_order_missing_user_header_401_integration(
    test_client: TestClient, mock_use_case: MagicMock
) -> None:
    resp = test_client.post(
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
    mock_use_case.handle.assert_not_called()


def test_create_order_domain_error_mapped_to_400(
    test_client: TestClient, mock_use_case: MagicMock
) -> None:
    # Arrange
    mock_use_case.handle.side_effect = DomainError("Simulated business rule failed")

    # Act
    resp = test_client.post(
        "/api/v1/orders",
        headers={"X-User-Id": "user-1"},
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

    # Assert
    assert resp.status_code == 400
    payload = resp.json()
    assert payload["code"] == 400
    assert payload["message"] == "Simulated business rule failed"
    assert payload["data"] is None
