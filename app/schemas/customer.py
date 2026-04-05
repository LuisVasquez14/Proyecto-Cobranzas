from datetime import datetime
from pydantic import BaseModel, EmailStr
from typing import Optional


class CustomerBase(BaseModel):
    full_name: str
    business_name: str | None = None
    document_type: str | None = None
    document_number: str | None = None
    phone: str | None = None
    email: EmailStr | None = None
    district_id: int | None = None
    address: str | None = None
    notes: str | None = None


class CustomerCreate(CustomerBase):
    pass


class CustomerUpdate(CustomerBase):
    pass




class CustomerResponse(CustomerBase):
    id: int
    company_id: int
    created_at: datetime

    # 👇 AGREGA ESTO
    province_id: Optional[int] = None
    department_id: Optional[int] = None

    class Config:
        from_attributes = True