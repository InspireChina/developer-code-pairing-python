from decimal import Decimal
from typing import Optional

from order_service.application.use_cases.create_order import (
    CreateOrderCommand,
    CreateOrderUseCase,
)
from order_service.domain.order import Order


class MockSaveOrderPort:
    def __init__(self) -> None:
        self.saved_order: Optional[Order] = None

    def save(self, order: Order) -> None:
        self.saved_order = order


def test_create_order_use_case_success() -> None:
    # Arrange
    mock_port = MockSaveOrderPort()
    use_case = CreateOrderUseCase(save_order_port=mock_port)

    cmd = CreateOrderCommand(
        user_id="user-123",
        merchant_id="merchant-456",
        items=[
            CreateOrderCommand.OrderItemDto(
                dish_id="dish-1", dish_name="Burger", quantity=2, price=Decimal("15.00")
            )
        ],
        delivery_info=CreateOrderCommand.DeliveryInfoDto(
            recipient_name="John Doe",
            recipient_phone="13800138000",
            address="123 Main St",
        ),
        remark="Extra spicy",
    )

    # Act
    result = use_case.handle(cmd)

    # Assert
    assert result.order_id is not None
    assert result.status == "PENDING_PAYMENT"
    assert result.pricing.items_total == Decimal("30.00")

    # Verify Mock
    assert mock_port.saved_order is not None
    assert mock_port.saved_order.id.value == result.order_id
    assert mock_port.saved_order.user_id.value == "user-123"
    assert len(mock_port.saved_order.items) == 1
    assert mock_port.saved_order.items[0].dish_name == "Burger"
    assert mock_port.saved_order.remark == "Extra spicy"
