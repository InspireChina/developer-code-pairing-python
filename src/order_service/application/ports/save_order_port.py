from typing import Protocol

from order_service.domain.order import Order


class SaveOrderPort(Protocol):
    def save(self, order: Order) -> None: ...
