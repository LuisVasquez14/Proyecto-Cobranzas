from pydantic import BaseModel


class DepartmentOut(BaseModel):
    id: int
    code: str
    name: str

    class Config:
        from_attributes = True


class ProvinceOut(BaseModel):
    id: int
    department_id: int
    code: str
    name: str

    class Config:
        from_attributes = True


class DistrictOut(BaseModel):
    id: int
    province_id: int
    code: str
    name: str

    class Config:
        from_attributes = True