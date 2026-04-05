from sqlalchemy import Column, Integer, String, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship

from app.db.database import Base


class Department(Base):
    __tablename__ = "departments"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String(2), unique=True, nullable=False, index=True)
    name = Column(String(100), nullable=False, index=True)

    provinces = relationship("Province", back_populates="department")


class Province(Base):
    __tablename__ = "provinces"

    id = Column(Integer, primary_key=True, index=True)
    department_id = Column(Integer, ForeignKey("departments.id"), nullable=False, index=True)
    code = Column(String(4), unique=True, nullable=False, index=True)
    name = Column(String(100), nullable=False, index=True)

    department = relationship("Department", back_populates="provinces")
    districts = relationship("District", back_populates="province")

    __table_args__ = (
        UniqueConstraint("department_id", "name", name="uq_province_department_name"),
    )


class District(Base):
    __tablename__ = "districts"

    id = Column(Integer, primary_key=True, index=True)
    province_id = Column(Integer, ForeignKey("provinces.id"), nullable=False, index=True)
    code = Column(String(6), unique=True, nullable=False, index=True)
    name = Column(String(100), nullable=False, index=True)

    province = relationship("Province", back_populates="districts")

    __table_args__ = (
        UniqueConstraint("province_id", "name", name="uq_district_province_name"),
    )