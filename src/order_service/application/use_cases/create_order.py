from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field

from order_service.application.ports.save_order_port import SaveOrderPort
from order_service.domain.order import (
    DeliveryInfo,
    DishId,
    MerchantId,
    Order,
    OrderItem,
    UserId,
)


class CreateOrderCommand(BaseModel):
    user_id: str
    merchant_id: str
    items: list["CreateOrderCommand.OrderItemDto"] = Field(min_length=1)
    delivery_info: "CreateOrderCommand.DeliveryInfoDto"
    remark: Optional[str] = Field(default=None, max_length=200)

    class OrderItemDto(BaseModel):
        dish_id: str
        dish_name: str
        quantity: int = Field(ge=1)
        price: Decimal = Field(ge=Decimal("0"))

    class DeliveryInfoDto(BaseModel):
        recipient_name: str
        recipient_phone: str
        address: str = Field(max_length=500)


class CreateOrderResult(BaseModel):
    order_id: str
    order_number: str
    status: str
    pricing: "CreateOrderResult.PricingDto"
    created_at: datetime

    class PricingDto(BaseModel):
        items_total: Decimal
        packaging_fee: Decimal
        delivery_fee: Decimal
        final_amount: Decimal


@dataclass
class CreateOrderUseCase:
    save_order_port: SaveOrderPort

    def handle(self, command: CreateOrderCommand) -> CreateOrderResult:
        items = [
            OrderItem(
                dish_id=DishId(dto.dish_id),
                dish_name=dto.dish_name,
                quantity=dto.quantity,
                price=dto.price,
            )
            for dto in command.items
        ]
        delivery_info = DeliveryInfo(
            recipient_name=command.delivery_info.recipient_name,
            recipient_phone=command.delivery_info.recipient_phone,
            address=command.delivery_info.address,
        )

        order = Order.create(
            user_id=UserId(command.user_id),
            merchant_id=MerchantId(command.merchant_id),
            items=items,
            delivery_info=delivery_info,
            remark=command.remark,
        )

        self.save_order_port.save(order)

        return CreateOrderResult(
            order_id=order.id.value,
            order_number=order.order_number.value,
            status=order.status.value,
            pricing=CreateOrderResult.PricingDto(
                items_total=order.pricing.items_total,
                packaging_fee=order.pricing.packaging_fee,
                delivery_fee=order.pricing.delivery_fee,
                final_amount=order.pricing.final_amount,
            ),
            created_at=order.created_at,
        )
