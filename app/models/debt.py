from datetime import datetime

from sqlalchemy import Column, Date, DateTime, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.orm import relationship

from app.db.database import Base


class Debt(Base):
    __tablename__ = "debts"

    id = Column(Integer, primary_key=True, index=True)

    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False, index=True)
    concept_id = Column(Integer, ForeignKey("debt_concepts.id"), nullable=False, index=True)
    # ── NUEVO: moneda de la deuda ───────────────────────────────────────────
    currency_id = Column(Integer, ForeignKey("currencies.id"), nullable=True, index=True)

    issue_date = Column(Date, nullable=False)
    due_date = Column(Date, nullable=False)

    total_amount = Column(Numeric(12, 2), nullable=False)
    pending_amount = Column(Numeric(12, 2), nullable=False)

    status = Column(String(30), default="pendiente", nullable=False)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    customer = relationship("Customer")
    company = relationship("Company")
    concept_rel = relationship("DebtConcept")
    # ── NUEVO ───────────────────────────────────────────────────────────────
    currency = relationship("Currency", back_populates="debts")