from pydantic import BaseModel, EmailStr


class RegisterRequest(BaseModel):
    company_name: str
    company_email: EmailStr
    company_ruc: str | None = None
    company_phone: str | None = None

    full_name: str
    email: EmailStr
    password: str 

class LoginRequest(BaseModel):
    email: EmailStr
    password: str


class Token(BaseModel):
    access_token: str
    token_type: str


class TokenData(BaseModel):
    user_id: int | None = None
    email: str | None = None
    company_id: int | None = None
    role: str | None = None