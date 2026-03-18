from datetime import datetime

from order_service.domain.order.order_number import generate_order_number


def test_generate_order_number_length() -> None:
    order_number = generate_order_number()
    assert len(order_number) == 20


def test_generate_order_number_format() -> None:
    now = datetime(2023, 1, 1, 12, 0, 0)
    order_number = generate_order_number(now)
    assert order_number.startswith("20230101120000")
    assert len(order_number) == 20
    assert order_number[14:].isdigit()
