from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.models.location import Department, Province, District
from app.schemas.location import DepartmentOut, ProvinceOut, DistrictOut

router = APIRouter(prefix="/locations", tags=["Locations"])


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@router.get("/departments", response_model=list[DepartmentOut])
def list_departments(db: Session = Depends(get_db)):
    return db.query(Department).order_by(Department.name.asc()).all()


@router.get("/provinces/{department_id}", response_model=list[ProvinceOut])
def list_provinces(department_id: int, db: Session = Depends(get_db)):
    return (
        db.query(Province)
        .filter(Province.department_id == department_id)
        .order_by(Province.name.asc())
        .all()
    )


@router.get("/districts/{province_id}", response_model=list[DistrictOut])
def list_districts(province_id: int, db: Session = Depends(get_db)):
    return (
        db.query(District)
        .filter(District.province_id == province_id)
        .order_by(District.name.asc())
        .all()
    )