from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, ForeignKey, Integer, String, Text
from sqlalchemy.orm import relationship

from app.db.database import Base


class Customer(Base):
    __tablename__ = "customers"

    id              = Column(Integer, primary_key=True, index=True)
    company_id      = Column(Integer, ForeignKey("companies.id"), nullable=False, index=True)

    full_name       = Column(String(150), nullable=False)
    business_name   = Column(String(150), nullable=True)
    document_type   = Column(String(20),  nullable=True)
    document_number = Column(String(30),  nullable=True)
    phone           = Column(String(20),  nullable=True)
    email           = Column(String(150), nullable=True)
    address         = Column(Text,        nullable=True)
    notes           = Column(Text,        nullable=True)

    # ── Ubicación ─────────────────────────────────────────────────────────────
    ubigeo      = Column(String(6),  nullable=True)   # código 6 dígitos INEI
    district_id = Column(Integer, ForeignKey("districts.id"), nullable=True)
    district    = relationship("District")

    # ── Campos SUNAT ──────────────────────────────────────────────────────────
    sunat_estado              = Column(String(30),  nullable=True)   # ACTIVO / INACTIVO
    sunat_condicion           = Column(String(30),  nullable=True)   # HABIDO / NO HABIDO
    sunat_agente_retencion    = Column(Boolean, default=False, nullable=True)
    sunat_agente_percepcion   = Column(Boolean, default=False, nullable=True)
    sunat_buen_contribuyente  = Column(Boolean, default=False, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    company = relationship("Company", backref="customers")