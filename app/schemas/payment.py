from datetime import date, datetime
from pydantic import BaseModel


class PaymentBase(BaseModel):
    payment_date: date
    amount: float
    reference: str | None = None
    notes: str | None = None


class PaymentCreate(PaymentBase):
    payment_method_id: int | None = None


class PaymentResponse(PaymentBase):
    id: int
    debt_id: int
    created_by: int
    payment_method_id: int | None = None
    payment_method_name: str | None = None
    customer_name: str | None = None
    debt_concept: str | None = None
    created_at: datetime

    class Config:
        from_attributes = True