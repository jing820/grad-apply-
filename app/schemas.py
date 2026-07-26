"""Pydantic request/response schemas."""
from __future__ import annotations

import datetime as dt

from pydantic import BaseModel, ConfigDict, EmailStr


class CustomerBase(BaseModel):
    name: str
    email: EmailStr
    gender: str
    birth_date: dt.date
    city: str


class CustomerCreate(CustomerBase):
    pass


class CustomerOut(CustomerBase):
    model_config = ConfigDict(from_attributes=True)

    customer_id: int
    signup_date: dt.date


class ProductBase(BaseModel):
    product_name: str
    category: str
    price: float
    cost: float


class ProductCreate(ProductBase):
    pass


class ProductOut(ProductBase):
    model_config = ConfigDict(from_attributes=True)

    product_id: int


class OrderItemCreate(BaseModel):
    product_id: int
    quantity: int
    unit_price: float


class OrderItemOut(OrderItemCreate):
    model_config = ConfigDict(from_attributes=True)

    order_item_id: int


class OrderCreate(BaseModel):
    customer_id: int
    status: str = "completed"
    items: list[OrderItemCreate]


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    order_id: int
    customer_id: int
    order_date: dt.datetime
    status: str
    items: list[OrderItemOut]
