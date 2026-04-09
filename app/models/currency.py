from datetime import datetime
 
from sqlalchemy import Boolean, Column, DateTime, Integer, Numeric, String
from sqlalchemy.orm import relationship
 
from app.db.database import Base
 
 
class Currency(Base):
    __tablename__ = "currencies"
 
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(10), unique=True, nullable=False, index=True)   # PEN, USD, EUR
    name = Column(String(100), nullable=False)                            # Sol, Dólar, Euro
    symbol = Column(String(10), nullable=False)                          # S/, $, €
    is_active = Column(Boolean, default=True, nullable=False)
    is_default = Column(Boolean, default=False, nullable=False)          # moneda por defecto de la empresa
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
 
    debts = relationship("Debt", back_populates="currency")
 