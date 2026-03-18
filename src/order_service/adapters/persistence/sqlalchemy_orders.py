from __future__ import annotations

import os
from dataclasses import dataclass
from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import (
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    create_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, relationship

from order_service.application.ports.save_order_port import SaveOrderPort
from order_service.domain.order import Order


class Base(DeclarativeBase):
    pass


class OrderRow(Base):
    __tablename__ = "orders"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    order_number: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    merchant_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(32), nullable=False)

    recipient_name: Mapped[str] = mapped_column(String(128), nullable=False)
    recipient_phone: Mapped[str] = mapped_column(String(32), nullable=False)
    address: Mapped[str] = mapped_column(String(512), nullable=False)

    remark: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    items_total: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    packaging_fee: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    delivery_fee: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    final_amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)

    items: Mapped[list["OrderItemRow"]] = relationship(
        back_populates="order", cascade="all, delete-orphan"
    )


class OrderItemRow(Base):
    __tablename__ = "order_items"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    order_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("orders.id"), nullable=False, index=True
    )

    dish_id: Mapped[str] = mapped_column(String(64), nullable=False)
    dish_name: Mapped[str] = mapped_column(String(256), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    subtotal: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)

    order: Mapped[OrderRow] = relationship(back_populates="items")


def _default_database_url() -> str:
    return "sqlite:///./order_service.db"


@dataclass
class SqlAlchemyOrderRepository(SaveOrderPort):
    database_url: str

    def __post_init__(self) -> None:
        self._engine = create_engine(self.database_url, future=True)
        Base.metadata.create_all(self._engine)

    @staticmethod
    def from_env() -> "SqlAlchemyOrderRepository":
        url = os.getenv("DATABASE_URL") or _default_database_url()
        return SqlAlchemyOrderRepository(database_url=url)

    def save(self, order: Order) -> None:
        with Session(self._engine) as session:
            self._save_in_session(session, order)
            session.commit()

    def _save_in_session(self, session: Session, order: Order) -> None:
        row = OrderRow(
            id=order.id.value,
            order_number=order.order_number.value,
            user_id=order.user_id.value,
            merchant_id=order.merchant_id.value,
            status=order.status.value,
            recipient_name=order.delivery_info.recipient_name,
            recipient_phone=order.delivery_info.recipient_phone,
            address=order.delivery_info.address,
            remark=order.remark,
            items_total=order.pricing.items_total,
            packaging_fee=order.pricing.packaging_fee,
            delivery_fee=order.pricing.delivery_fee,
            final_amount=order.pricing.final_amount,
            created_at=order.created_at,
            updated_at=order.updated_at,
            items=[
                OrderItemRow(
                    dish_id=i.dish_id.value,
                    dish_name=i.dish_name,
                    quantity=i.quantity,
                    price=i.price,
                    subtotal=i.subtotal(),
                )
                for i in order.items
            ],
        )
        session.add(row)
