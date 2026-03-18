from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Optional

from order_service.domain.common.errors import DomainError
from order_service.domain.common.identities import generate_id
from order_service.domain.order.order_number import generate_order_number
from order_service.domain.order.status import OrderStatus
from order_service.domain.order.types import MerchantId, OrderId, OrderNumber, UserId
from order_service.domain.order.value_objects import DeliveryInfo, OrderItem, Pricing


@dataclass
class Order:
    id: OrderId
    order_number: OrderNumber
    user_id: UserId
    merchant_id: MerchantId
    items: list[OrderItem]
    delivery_info: DeliveryInfo
    remark: Optional[str]
    status: OrderStatus
    pricing: Pricing
    created_at: datetime
    updated_at: datetime

    @staticmethod
    def create(
        *,
        user_id: UserId,
        merchant_id: MerchantId,
        items: list[OrderItem],
        delivery_info: DeliveryInfo,
        remark: Optional[str],
        now: Optional[datetime] = None,
    ) -> "Order":
        if not items:
            raise DomainError("订单必须至少包含一个餐品")
        if remark is not None and len(remark) > 200:
            raise DomainError("备注长度不能超过200字符")

        ts = now or datetime.now(tz=timezone.utc)
        pricing = Pricing.calculate(items)

        return Order(
            id=OrderId(generate_id()),
            order_number=OrderNumber(generate_order_number(ts.astimezone())),
            user_id=user_id,
            merchant_id=merchant_id,
            items=list(items),
            delivery_info=delivery_info,
            remark=remark,
            status=OrderStatus.PENDING_PAYMENT,
            pricing=pricing,
            created_at=ts,
            updated_at=ts,
        )
