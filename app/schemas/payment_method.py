from datetime import datetime
from pydantic import BaseModel


class PaymentMethodBase(BaseModel):
    name: str
    description: str | None = None


class PaymentMethodCreate(PaymentMethodBase):
    pass


class PaymentMethodResponse(PaymentMethodBase):
    id: int
    company_id: int
    created_at: datetime

    class Config:
        from_attributes = True