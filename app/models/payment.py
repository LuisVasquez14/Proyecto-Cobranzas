from datetime import datetime

from sqlalchemy import Column, Date, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import relationship

from app.db.database import Base


class Payment(Base):
    __tablename__ = "payments"

    id              = Column(Integer, primary_key=True, index=True)
    debt_id         = Column(Integer, ForeignKey("debts.id"), nullable=False, index=True)
    created_by      = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)

    payment_date    = Column(Date, nullable=False)
    amount          = Column(Numeric(12, 2), nullable=False)   # en moneda de la deuda

    # ── Campos cross-moneda ───────────────────────────────────────────────────
    amount_received  = Column(Numeric(12, 2), nullable=True)   # monto real recibido del cliente
    payment_currency = Column(String(10), nullable=True)       # moneda en que pagó (ej: PEN)
    exchange_rate    = Column(Numeric(10, 4), nullable=True)   # TC venta usado (si aplica)
    # ─────────────────────────────────────────────────────────────────────────

    payment_method_id = Column(Integer, ForeignKey("payment_methods.id"), nullable=True, index=True)
    reference         = Column(String(100), nullable=True)
    notes             = Column(Text, nullable=True)
    created_at        = Column(DateTime, default=datetime.utcnow, nullable=False)

    debt             = relationship("Debt")
    user             = relationship("User")
    payment_method_rel = relationship("PaymentMethod")