from datetime import datetime
from typing import Optional
from pydantic import BaseModel, EmailStr


class CustomerBase(BaseModel):
    full_name:       str
    business_name:   str | None = None
    document_type:   str | None = None
    document_number: str | None = None
    phone:           str | None = None
    email:           EmailStr | None = None
    address:         str | None = None
    notes:           str | None = None
    # Ubicación
    ubigeo:          str | None = None
    district_id:     int | None = None
    # Campos SUNAT
    sunat_estado:             str | None  = None
    sunat_condicion:          str | None  = None
    sunat_agente_retencion:   bool | None = None
    sunat_agente_percepcion:  bool | None = None
    sunat_buen_contribuyente: bool | None = None


class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(CustomerBase):
    pass


class CustomerResponse(CustomerBase):
    id:            int
    company_id:    int
    created_at:    datetime
    # Derivados de ubicación (calculados en el router)
    province_id:   Optional[int] = None
    department_id: Optional[int] = None

    class Config:
        from_attributes = True