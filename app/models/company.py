from sqlalchemy import Column, Integer, String, DateTime
from datetime import datetime
from datetime import datetime

from sqlalchemy import Column, DateTime, Integer, String

from app.db.database import Base


class Company(Base):
    __tablename__ = "companies"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(150), nullable=False)
    email = Column(String(150), unique=True, nullable=False, index=True)
    ruc = Column(String(11), nullable=True)
    phone = Column(String(20), nullable=True)
    plan = Column(String(30), default="basic", nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)