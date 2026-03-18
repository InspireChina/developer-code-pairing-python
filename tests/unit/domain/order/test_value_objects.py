from decimal import Decimal

import pytest

from order_service.domain.common.errors import DomainError
from order_service.domain.order import DeliveryInfo, DishId, OrderItem, Pricing


class TestDeliveryInfo:
    def test_delivery_info_success(self) -> None:
        info = DeliveryInfo(
            recipient_name="Zhang San", recipient_phone="13800138000", address="Beijing"
        )
        assert info.recipient_name == "Zhang San"
        assert info.recipient_phone == "13800138000"
        assert info.address == "Beijing"

    @pytest.mark.parametrize(
        "bad_phone",
        ["", "123", "23800138000", "1380013800a"],
    )
    def test_invalid_phone(self, bad_phone: str) -> None:
        with pytest.raises(DomainError, match="手机号格式不正确"):
            DeliveryInfo(recipient_name="a", recipient_phone=bad_phone, address="addr")

    def test_empty_name(self) -> None:
        with pytest.raises(DomainError, match="收货人姓名不能为空"):
            DeliveryInfo(recipient_name=" ", recipient_phone="13800138000", address="addr")

    def test_empty_address(self) -> None:
        with pytest.raises(DomainError, match="收货地址不能为空"):
            DeliveryInfo(recipient_name="a", recipient_phone="13800138000", address=" ")

    def test_address_too_long(self) -> None:
        with pytest.raises(DomainError, match="收货地址长度不能超过500字符"):
            DeliveryInfo(recipient_name="a", recipient_phone="13800138000", address="x" * 501)


class TestOrderItem:
    def test_order_item_success(self) -> None:
        item = OrderItem(dish_id=DishId("d1"), dish_name="Rice", quantity=2, price=Decimal("10.00"))
        assert item.subtotal() == Decimal("20.00")

    def test_invalid_quantity(self) -> None:
        with pytest.raises(DomainError, match="数量必须大于0"):
            OrderItem(dish_id=DishId("d1"), dish_name="Rice", quantity=0, price=Decimal("10.00"))

    def test_invalid_price(self) -> None:
        with pytest.raises(DomainError, match="价格必须大于等于0"):
            OrderItem(dish_id=DishId("d1"), dish_name="Rice", quantity=1, price=Decimal("-1.00"))

    def test_empty_dish_name(self) -> None:
        with pytest.raises(DomainError, match="餐品名称不能为空"):
            OrderItem(dish_id=DishId("d1"), dish_name=" ", quantity=1, price=Decimal("10.00"))


class TestPricing:
    def test_pricing_calculation(self) -> None:
        items = [
            OrderItem(dish_id=DishId("d1"), dish_name="A", quantity=2, price=Decimal("10.00")),
        ]
        pricing = Pricing.calculate(items)

        assert pricing.items_total == Decimal("20.00")
        assert pricing.packaging_fee == Decimal("1.00")
        assert pricing.delivery_fee == Decimal("3.00")
        assert pricing.final_amount == Decimal("24.00")
