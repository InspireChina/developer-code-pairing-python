from dataclasses import dataclass


@dataclass(frozen=True)
class OrderId:
    value: str


@dataclass(frozen=True)
class UserId:
    value: str


@dataclass(frozen=True)
class MerchantId:
    value: str


@dataclass(frozen=True)
class DishId:
    value: str


@dataclass(frozen=True)
class OrderNumber:
    value: str
