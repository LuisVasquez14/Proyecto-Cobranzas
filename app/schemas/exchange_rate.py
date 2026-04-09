from datetime import date, datetime
from pydantic import BaseModel


class ExchangeRateBase(BaseModel):
    date: date
    currency: str
    buy_rate: float
    sell_rate: float
    source: str = "manual"


class ExchangeRateCreate(ExchangeRateBase):
    pass


class ExchangeRateUpdate(BaseModel):
    buy_rate: float
    sell_rate: float
    source: str | None = None


class ExchangeRateResponse(ExchangeRateBase):
    id: int
    created_at: datetime

    class Config:
        from_attributes = True