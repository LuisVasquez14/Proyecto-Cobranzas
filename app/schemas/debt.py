from datetime import date, datetime
from pydantic import BaseModel


class DebtBase(BaseModel):
    customer_id: int
    issue_date: date
    due_date: date
    total_amount: float
    notes: str | None = None


class DebtCreate(DebtBase):
    concept_id: int


class DebtResponse(DebtBase):
    id: int
    company_id: int
    concept_id: int
    concept_name: str | None = None
    pending_amount: float
    status: str
    customer_name: str | None = None
    created_at: datetime

    class Config:
        from_attributes = True