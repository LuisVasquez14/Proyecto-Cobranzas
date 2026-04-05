from datetime import datetime
from pydantic import BaseModel


class ReminderPreviewResponse(BaseModel):
    debt_id: int
    customer_id: int
    phone: str
    message: str
    whatsapp_url: str


class ReminderResponse(BaseModel):
    id: int
    debt_id: int
    customer_id: int
    created_by: int
    channel: str
    message: str
    status: str
    sent_at: datetime
    created_at: datetime

    class Config:
        from_attributes = True