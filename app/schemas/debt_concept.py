from datetime import datetime
from pydantic import BaseModel


class DebtConceptBase(BaseModel):
    name: str
    description: str | None = None


class DebtConceptCreate(DebtConceptBase):
    pass


class DebtConceptResponse(DebtConceptBase):
    id: int
    company_id: int
    created_at: datetime

    class Config:
        from_attributes = True