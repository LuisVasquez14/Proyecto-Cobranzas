from datetime import date, datetime
from pydantic import BaseModel


class PaymentBase(BaseModel):
    payment_date: date
    amount: float
    reference: str | None = None
    notes: str | None = None


class PaymentCreate(PaymentBase):
    payment_method_id: int | None = None
    payment_currency: str | None = None   # si es None, se asume la moneda de la deuda


class PaymentResponse(PaymentBase):
    id: int
    debt_id: int
    created_by: int
    amount_received: float | None = None      # monto en la moneda que pagó el cliente
    payment_currency: str | None = None       # moneda en que pagó
    exchange_rate: float | None = None        # TC venta usado
    debt_currency_code: str | None = None     # moneda de la deuda
    payment_method_id: int | None = None
    payment_method_name: str | None = None
    customer_name: str | None = None
    debt_concept: str | None = None
    created_at: datetime

    class Config:
        from_attributes = True