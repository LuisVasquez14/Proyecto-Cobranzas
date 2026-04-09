from datetime import date, datetime
from pydantic import BaseModel


class DebtBase(BaseModel):
    customer_id: int
    issue_date: date
    due_date: date
    total_amount: float
    notes: str | None = None
    # ── NUEVO ───────────────────────────────────────────────────────────────
    currency_id: int | None = None   # si es None, el router usará la moneda default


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
    # ── NUEVO ───────────────────────────────────────────────────────────────
    currency_code: str | None = None
    currency_symbol: str | None = None

    class Config:
        from_attributes = True