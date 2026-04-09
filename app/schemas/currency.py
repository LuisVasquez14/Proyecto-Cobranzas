from datetime import datetime
from pydantic import BaseModel
 
 
class CurrencyBase(BaseModel):
    code: str
    name: str
    symbol: str
    is_active: bool = True
    is_default: bool = False
 
 
class CurrencyCreate(CurrencyBase):
    pass
 
 
class CurrencyUpdate(BaseModel):
    name: str | None = None
    symbol: str | None = None
    is_active: bool | None = None
    is_default: bool | None = None
 
 
class CurrencyResponse(CurrencyBase):
    id: int
    created_at: datetime
 
    class Config:
        from_attributes = True
 