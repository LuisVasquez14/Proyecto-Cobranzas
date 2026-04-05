from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.db.database import Base


class Reminder(Base):
    __tablename__ = "reminders"

    id = Column(Integer, primary_key=True, index=True)

    debt_id = Column(Integer, ForeignKey("debts.id"), nullable=False, index=True)
    customer_id = Column(Integer, ForeignKey("customers.id"), nullable=False, index=True)
    created_by = Column(Integer, ForeignKey("users.id"), nullable=False)

    channel = Column(String(20), default="whatsapp", nullable=False)
    message = Column(Text, nullable=False)
    status = Column(String(20), default="generated", nullable=False)
    sent_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    debt = relationship("Debt")
    customer = relationship("Customer")
    user = relationship("User")