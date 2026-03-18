from datetime import datetime, timezone
from decimal import Decimal

from sqlalchemy.orm import Session

from order_service.adapters.persistence.sqlalchemy_orders import (
    OrderItemRow,
    OrderRow,
    SqlAlchemyOrderRepository,
)
from order_service.domain.order import (
    DeliveryInfo,
    DishId,
    MerchantId,
    Order,
    OrderId,
    OrderItem,
    OrderNumber,
    OrderStatus,
    Pricing,
    UserId,
)


def test_sqlalchemy_repository_save() -> None:
    # Arrange
    repo = SqlAlchemyOrderRepository(database_url="sqlite:///:memory:")

    now = datetime(2026, 3, 16, 12, 0, 0, tzinfo=timezone.utc)
    order = Order(
        id=OrderId("test-id-123"),
        order_number=OrderNumber("TEST2026"),
        user_id=UserId("user-1"),
        merchant_id=MerchantId("merchant-1"),
        items=[
            OrderItem(
                dish_id=DishId("dish-1"),
                dish_name="Spicy Chicken",
                quantity=2,
                price=Decimal("15.50"),
            ),
            OrderItem(
                dish_id=DishId("dish-2"),
                dish_name="Rice",
                quantity=1,
                price=Decimal("2.00"),
            ),
        ],
        delivery_info=DeliveryInfo(
            recipient_name="Alice", recipient_phone="13800138000", address="Test Addr"
        ),
        remark="No onions",
        status=OrderStatus.PENDING_PAYMENT,
        pricing=Pricing(
            items_total=Decimal("33.00"),
            packaging_fee=Decimal("1.00"),
            delivery_fee=Decimal("3.00"),
            final_amount=Decimal("37.00"),
        ),
        created_at=now,
        updated_at=now,
    )

    # Act
    repo.save(order)

    # Assert
    # Manually check the database to ensure it was saved correctly
    with Session(repo._engine) as session:
        saved_order = session.query(OrderRow).filter_by(id=order.id.value).first()

        assert saved_order is not None
        assert saved_order.order_number == "TEST2026"
        assert saved_order.user_id == "user-1"
        assert saved_order.merchant_id == "merchant-1"
        assert saved_order.status == "PENDING_PAYMENT"
        assert saved_order.recipient_name == "Alice"
        assert saved_order.recipient_phone == "13800138000"
        assert saved_order.address == "Test Addr"
        assert saved_order.remark == "No onions"
        assert saved_order.items_total == Decimal("33.00")

        # Check items
        assert len(saved_order.items) == 2
        items = sorted(saved_order.items, key=lambda i: i.dish_id)

        assert items[0].dish_id == "dish-1"
        assert items[0].dish_name == "Spicy Chicken"
        assert items[0].quantity == 2
        assert items[0].price == Decimal("15.50")
        assert items[0].subtotal == Decimal("31.00")

        assert items[1].dish_id == "dish-2"
        assert items[1].dish_name == "Rice"
        assert items[1].quantity == 1
        assert items[1].price == Decimal("2.00")
        assert items[1].subtotal == Decimal("2.00")
