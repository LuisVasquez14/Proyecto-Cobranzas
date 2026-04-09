from datetime import datetime

from sqlalchemy import Column, Date, DateTime, Integer, Numeric, String, UniqueConstraint
from sqlalchemy.orm import relationship

from app.db.database import Base


class ExchangeRate(Base):
    __tablename__ = "exchange_rates"

    id         = Column(Integer, primary_key=True, index=True)
    date       = Column(Date, nullable=False, index=True)
    currency   = Column(String(10), nullable=False)        # USD, EUR, etc.
    buy_rate   = Column(Numeric(10, 4), nullable=False)    # compra
    sell_rate  = Column(Numeric(10, 4), nullable=False)    # venta
    source     = Column(String(50), nullable=False)        # "SUNAT" | "exchangerate-api"
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    __table_args__ = (
        UniqueConstraint("date", "currency", name="uq_exchange_rate_date_currency"),
    )