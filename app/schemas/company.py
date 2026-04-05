from pydantic import BaseModel

class CompanyCreate(BaseModel):
    name: str
    email: str
    ruc: str | None = None
    phone: str | None = None

class CompanyResponse(CompanyCreate):
    id: int

    class Config:
        from_attributes = True