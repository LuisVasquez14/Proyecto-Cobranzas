from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.database import get_db
from app.models.customer import Customer
from app.models.user import User
from app.models.document_type import DocumentType
from app.schemas.customer import CustomerCreate, CustomerResponse, CustomerUpdate
import re


router = APIRouter(prefix="/customers", tags=["Customers"])


def validate_document(document_type: str | None, document_number: str | None):
    if not document_type or not document_number:
        return

    doc_type = document_type.strip().upper()
    doc_number = document_number.strip()

    if doc_type == "1":
        if not re.fullmatch(r"\d{8}", doc_number):
            raise HTTPException(status_code=400, detail="El DNI debe tener exactamente 8 dígitos")

    if doc_type == "6":
        if not re.fullmatch(r"\d{11}", doc_number):
            raise HTTPException(status_code=400, detail="El RUC debe tener exactamente 11 dígitos")


@router.post("/", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
def create_customer(
    data: CustomerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    
    print("document_type:", repr(data.document_type))
    print("document_number:", repr(data.document_number))
    validate_document(data.document_type, data.document_number)

    if data.document_number:
        existing_customer = (
            db.query(Customer)
            .filter(
                Customer.company_id == current_user.company_id,
                Customer.document_number == data.document_number,
            )
            .first()
        )
        if existing_customer:
            raise HTTPException(status_code=400, detail="Ese documento ya existe en tu empresa")

    customer = Customer(
        company_id=current_user.company_id,
        full_name=data.full_name,
        business_name=data.business_name,
        document_type=data.document_type,
        document_number=data.document_number,
        phone=data.phone,
        email=data.email,
        district_id=data.district_id,
        address=data.address,
        notes=data.notes,
    )

    db.add(customer)
    db.commit()
    db.refresh(customer)
    return {
    "id": customer.id,
    "full_name": customer.full_name,
    "business_name": customer.business_name,
    "document_type": customer.document_type,
    "document_number": customer.document_number,
    "phone": customer.phone,
    "email": customer.email,
    "address": customer.address,
    "notes": customer.notes,

    # 👇 ESTO ES LO IMPORTANTE
    "district_id": customer.district_id,
    "province_id": customer.district.province.id if customer.district else None,
    "department_id": (
        customer.district.province.department.id
        if customer.district else None
    )
}


@router.get("/")
def list_customers(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(Customer, DocumentType)
        .outerjoin(DocumentType, DocumentType.code == Customer.document_type)
        .filter(Customer.company_id == current_user.company_id)
        .order_by(Customer.id.desc())
        .all()
    )

    results = []
    for customer, doc_type in rows:
        results.append({
            "id": customer.id,
            "full_name": customer.full_name,
            "document_type": customer.document_type,
            "document_type_name": doc_type.name if doc_type else customer.document_type,
            "document_number": customer.document_number,
            "phone": customer.phone,
            "email": customer.email,
        })

    return results


@router.get("/{customer_id}", response_model=CustomerResponse)
def get_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    customer = (
        db.query(Customer)
        .filter(
            Customer.id == customer_id,
            Customer.company_id == current_user.company_id,
        )
        .first()
    )

    if not customer:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")

    return {
        "id": customer.id,
        "company_id": customer.company_id,
        "created_at": customer.created_at,
        "full_name": customer.full_name,
        "business_name": customer.business_name,
        "document_type": customer.document_type,
        "document_number": customer.document_number,
        "phone": customer.phone,
        "email": customer.email,
        "address": customer.address,
        "notes": customer.notes,

        # 👇 CLAVE
        "district_id": customer.district_id,
        "province_id": customer.district.province.id if customer.district else None,
        "department_id": (
            customer.district.province.department.id
            if customer.district else None
        )
    }




@router.put("/{customer_id}", response_model=CustomerResponse)
def update_customer(
    customer_id: int,
    data: CustomerUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    
    print("document_type:", repr(data.document_type))
    print("document_number:", repr(data.document_number))
    validate_document(data.document_type, data.document_number)

    customer = (
        db.query(Customer)
        .filter(
            Customer.id == customer_id,
            Customer.company_id == current_user.company_id,
        )
        .first()
    )

    if not customer:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")

    if data.document_number:
        existing_customer = (
            db.query(Customer)
            .filter(
                Customer.company_id == current_user.company_id,
                Customer.document_number == data.document_number,
                Customer.id != customer_id,
            )
            .first()
        )
        if existing_customer:
            raise HTTPException(status_code=400, detail="Ese documento ya existe en tu empresa")

    for field, value in data.model_dump().items():
        setattr(customer, field, value)

    db.commit()
    db.refresh(customer)
    return customer


@router.delete("/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    customer = (
        db.query(Customer)
        .filter(
            Customer.id == customer_id,
            Customer.company_id == current_user.company_id,
        )
        .first()
    )

    if not customer:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")

    db.delete(customer)
    db.commit()
    return