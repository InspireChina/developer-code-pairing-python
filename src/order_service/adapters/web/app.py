from __future__ import annotations

from decimal import Decimal
import os
from typing import Optional

from fastapi import Depends, FastAPI, Header, HTTPException, status
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from order_service.application.use_cases.create_order import (
    CreateOrderCommand,
    CreateOrderResult,
    CreateOrderUseCase,
)

from order_service.domain.common.errors import DomainError
from order_service.adapters.persistence.in_memory_orders import InMemoryOrderRepository
from order_service.adapters.persistence.sqlalchemy_orders import SqlAlchemyOrderRepository


app = FastAPI(title="Order Creation Service", version="0.1.0")


class CreateOrderRequest(BaseModel):
    merchant_id: str = Field(..., min_length=1)
    items: list["CreateOrderRequest.OrderItemRequest"] = Field(min_length=1)
    delivery_info: "CreateOrderRequest.DeliveryInfoRequest"
    remark: Optional[str] = Field(default=None, max_length=200)

    class OrderItemRequest(BaseModel):
        dish_id: str
        dish_name: str
        quantity: int = Field(ge=1)
        price: Decimal = Field(ge=Decimal("0"))

    class DeliveryInfoRequest(BaseModel):
        recipient_name: str
        recipient_phone: str
        address: str = Field(max_length=500)


class CreateOrderResponse(BaseModel):
    code: int
    message: str
    data: Optional["CreateOrderResponse.OrderData"]

    class OrderData(BaseModel):
        order_id: str
        order_number: str
        status: str
        pricing: "CreateOrderResponse.PricingData"
        created_at: str

    class PricingData(BaseModel):
        items_total: Decimal
        packaging_fee: Decimal
        delivery_fee: Decimal
        final_amount: Decimal


def _build_use_case() -> CreateOrderUseCase:
    # If DATABASE_URL is set, use a real DB (SQLite/MySQL via SQLAlchemy).
    # Otherwise default to in-memory storage for fast local usage/tests.
    if os.getenv("DATABASE_URL"):
        repo = SqlAlchemyOrderRepository.from_env()
    else:
        repo = InMemoryOrderRepository()
    return CreateOrderUseCase(save_order_port=repo)


_use_case = _build_use_case()


def get_use_case() -> CreateOrderUseCase:
    return _use_case


@app.exception_handler(DomainError)
def domain_error_handler(_, exc: DomainError):  # type: ignore[no-untyped-def]
    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=CreateOrderResponse(code=400, message=str(exc), data=None).model_dump(),
    )


@app.post("/api/v1/orders", status_code=status.HTTP_201_CREATED, response_model=CreateOrderResponse)
def create_order(
    request: CreateOrderRequest,
    x_user_id: Optional[str] = Header(default=None, alias="X-User-Id"),
    use_case: CreateOrderUseCase = Depends(get_use_case),
) -> CreateOrderResponse:
    if not x_user_id:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Missing X-User-Id")

    cmd = CreateOrderCommand(
        user_id=x_user_id,
        merchant_id=request.merchant_id,
        items=[
            CreateOrderCommand.OrderItemDto(
                dish_id=i.dish_id, dish_name=i.dish_name, quantity=i.quantity, price=i.price
            )
            for i in request.items
        ],
        delivery_info=CreateOrderCommand.DeliveryInfoDto(
            recipient_name=request.delivery_info.recipient_name,
            recipient_phone=request.delivery_info.recipient_phone,
            address=request.delivery_info.address,
        ),
        remark=request.remark,
    )

    result: CreateOrderResult = use_case.handle(cmd)

    return CreateOrderResponse(
        code=0,
        message="订单创建成功",
        data=CreateOrderResponse.OrderData(
            order_id=result.order_id,
            order_number=result.order_number,
            status=result.status,
            pricing=CreateOrderResponse.PricingData(
                items_total=result.pricing.items_total,
                packaging_fee=result.pricing.packaging_fee,
                delivery_fee=result.pricing.delivery_fee,
                final_amount=result.pricing.final_amount,
            ),
            created_at=result.created_at.isoformat(),
        ),
    )
