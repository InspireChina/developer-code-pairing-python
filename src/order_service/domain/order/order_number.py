from datetime import datetime
from random import randint
from typing import Optional


def generate_order_number(now: Optional[datetime] = None) -> str:
    timestamp = (now or datetime.now()).strftime("%Y%m%d%H%M%S")
    random_part = f"{randint(0, 999_999):06d}"
    return f"{timestamp}{random_part}"
