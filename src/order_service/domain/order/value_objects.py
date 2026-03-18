import re
from dataclasses import dataclass
from decimal import Decimal

from order_service.domain.common.errors import DomainError
from order_service.domain.order.types import DishId


_PHONE_RE = re.compile(r"^1[3-9]\d{9}$")
_MAX_ADDRESS_LEN = 500


@dataclass(frozen=True)
class DeliveryInfo:
    recipient_name: str
    recipient_phone: str
    address: str

    def __post_init__(self) -> None:
        if not self.recipient_name or not self.recipient_name.strip():
            raise DomainError("收货人姓名不能为空")
        if not self.recipient_phone or not _PHONE_RE.match(self.recipient_phone):
            raise DomainError("手机号格式不正确")
        if not self.address or not self.address.strip():
            raise DomainError("收货地址不能为空")
        if len(self.address) > _MAX_ADDRESS_LEN:
            raise DomainError(f"收货地址长度不能超过{_MAX_ADDRESS_LEN}字符")


@dataclass(frozen=True)
class OrderItem:
    dish_id: DishId
    dish_name: str
    quantity: int
    price: Decimal

    def __post_init__(self) -> None:
        if self.dish_id is None or not self.dish_id.value:
            raise DomainError("餐品ID不能为空")
        if not self.dish_name or not self.dish_name.strip():
            raise DomainError("餐品名称不能为空")
        if self.quantity <= 0:
            raise DomainError("数量必须大于0")
        if self.price is None or self.price < Decimal("0"):
            raise DomainError("价格必须大于等于0")

    def subtotal(self) -> Decimal:
        return self.price * Decimal(self.quantity)


@dataclass(frozen=True)
class Pricing:
    items_total: Decimal
    packaging_fee: Decimal
    delivery_fee: Decimal
    final_amount: Decimal

    PACKAGING_FEE = Decimal("1.00")
    DELIVERY_FEE = Decimal("3.00")

    @staticmethod
    def calculate(items: list[OrderItem]) -> "Pricing":
        items_total = items[0].subtotal() if items else Decimal("0")
        final_amount = items_total + Pricing.PACKAGING_FEE + Pricing.DELIVERY_FEE
        return Pricing(
            items_total=items_total,
            packaging_fee=Pricing.PACKAGING_FEE,
            delivery_fee=Pricing.DELIVERY_FEE,
            final_amount=final_amount,
        )
