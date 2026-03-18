from decimal import Decimal

import pytest

from order_service.domain.common.errors import DomainError
from order_service.domain.order import DeliveryInfo, DishId, MerchantId, Order, OrderItem, UserId


class TestOrder:
    def test_create_order_success(self) -> None:
        order = Order.create(
            user_id=UserId("u1"),
            merchant_id=MerchantId("m1"),
            items=[
                OrderItem(
                    dish_id=DishId("d1"), dish_name="Rice", quantity=2, price=Decimal("10.00")
                ),
            ],
            delivery_info=DeliveryInfo(
                recipient_name="Zhang San",
                recipient_phone="13800138000",
                address="Somewhere",
            ),
            remark="no spicy",
        )

        assert order.id.value
        assert len(order.order_number.value) == 20  # yyyyMMddHHmmss + 6
        assert order.pricing.items_total == Decimal("20.00")
        assert order.pricing.final_amount == (Decimal("20.00") + Decimal("1.00") + Decimal("3.00"))
        assert order.remark == "no spicy"

    def test_order_must_have_items(self) -> None:
        with pytest.raises(DomainError, match="订单必须至少包含一个餐品"):
            Order.create(
                user_id=UserId("u1"),
                merchant_id=MerchantId("m1"),
                items=[],
                delivery_info=DeliveryInfo(
                    recipient_name="a",
                    recipient_phone="13800138000",
                    address="addr",
                ),
                remark=None,
            )

    def test_remark_too_long(self) -> None:
        with pytest.raises(DomainError, match="备注长度不能超过200字符"):
            Order.create(
                user_id=UserId("u1"),
                merchant_id=MerchantId("m1"),
                items=[
                    OrderItem(
                        dish_id=DishId("d1"),
                        dish_name="Rice",
                        quantity=1,
                        price=Decimal("1.00"),
                    ),
                ],
                delivery_info=DeliveryInfo(
                    recipient_name="a",
                    recipient_phone="13800138000",
                    address="addr",
                ),
                remark="x" * 201,
            )
