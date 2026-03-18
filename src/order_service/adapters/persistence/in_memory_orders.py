from dataclasses import dataclass, field

from order_service.application.ports.save_order_port import SaveOrderPort
from order_service.domain.order import Order


@dataclass
class InMemoryOrderRepository(SaveOrderPort):
    orders_by_id: dict[str, Order] = field(default_factory=dict)

    def save(self, order: Order) -> None:
        self.orders_by_id[order.id.value] = order
