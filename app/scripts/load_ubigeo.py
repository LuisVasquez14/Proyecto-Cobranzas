import json
from pathlib import Path

from sqlalchemy.orm import Session

from app.db.database import SessionLocal
from app.models.location import Department, Province, District

JSON_PATH = Path(__file__).resolve().parent / "ubigeo_peru.json"


def normalize_text(value: str) -> str:
    return value.strip().upper()


def get_or_create_department(db: Session, code: str, name: str) -> Department:
    item = db.query(Department).filter(Department.code == code).first()
    if item:
        item.name = name
        return item

    item = Department(code=code, name=name)
    db.add(item)
    db.flush()
    return item


def get_or_create_province(db: Session, department_id: int, code: str, name: str) -> Province:
    item = db.query(Province).filter(Province.code == code).first()
    if item:
        item.department_id = department_id
        item.name = name
        return item

    item = Province(department_id=department_id, code=code, name=name)
    db.add(item)
    db.flush()
    return item


def get_or_create_district(db: Session, province_id: int, code: str, name: str) -> District:
    item = db.query(District).filter(District.code == code).first()
    if item:
        item.province_id = province_id
        item.name = name
        return item

    item = District(province_id=province_id, code=code, name=name)
    db.add(item)
    db.flush()
    return item


def seed():
    if not JSON_PATH.exists():
        raise FileNotFoundError(f"No existe el archivo: {JSON_PATH}")

    with open(JSON_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    db = SessionLocal()
    try:
        for dep in data:
            department = get_or_create_department(
                db,
                str(dep["code"]).strip(),
                normalize_text(dep["name"])
            )

            for prov in dep.get("provinces", []):
                province = get_or_create_province(
                    db,
                    department.id,
                    str(prov["code"]).strip(),
                    normalize_text(prov["name"])
                )

                for dist in prov.get("districts", []):
                    get_or_create_district(
                        db,
                        province.id,
                        str(dist["code"]).strip(),
                        normalize_text(dist["name"])
                    )

        db.commit()
        print("Ubigeo cargado correctamente.")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    seed()