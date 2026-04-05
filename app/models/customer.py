from datetime import datetime

from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.db.database import Base


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    company_id = Column(Integer, ForeignKey("companies.id"), nullable=False, index=True)

    full_name = Column(String(150), nullable=False)
    business_name = Column(String(150), nullable=True)
    document_type = Column(String(20), nullable=True)
    document_number = Column(String(30), nullable=True)
    phone = Column(String(20), nullable=True)
    email = Column(String(150), nullable=True)
    address = Column(Text, nullable=True)
    notes = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    company = relationship("Company", backref="customers")

    district_id = Column(Integer, ForeignKey("districts.id"), nullable=True)
    district = relationship("District")