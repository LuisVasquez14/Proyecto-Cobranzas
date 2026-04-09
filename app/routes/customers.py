import re

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.database import get_db
from app.models.customer import Customer
from app.models.document_type import DocumentType
from app.models.location import District
from app.models.user import User
from app.schemas.customer import CustomerCreate, CustomerResponse, CustomerUpdate

router = APIRouter(prefix="/customers", tags=["Customers"])


# ── Helpers ───────────────────────────────────────────────────────────────────

def validate_document(document_type: str | None, document_number: str | None):
    if not document_type or not document_number:
        return
    doc_type   = document_type.strip().upper()
    doc_number = document_number.strip()
    if doc_type == "1" and not re.fullmatch(r"\d{8}", doc_number):
        raise HTTPException(status_code=400, detail="El DNI debe tener exactamente 8 dígitos")
    if doc_type == "6" and not re.fullmatch(r"\d{11}", doc_number):
        raise HTTPException(status_code=400, detail="El RUC debe tener exactamente 11 dígitos")


def _build_response(customer: Customer) -> dict:
    """Construye el dict de respuesta incluyendo province_id y department_id."""
    province   = customer.district.province            if customer.district else None
    department = customer.district.province.department if customer.district else None

    return {
        "id":             customer.id,
        "company_id":     customer.company_id,
        "created_at":     customer.created_at,
        "full_name":      customer.full_name,
        "business_name":  customer.business_name,
        "document_type":  customer.document_type,
        "document_number": customer.document_number,
        "phone":          customer.phone,
        "email":          customer.email,
        "address":        customer.address,
        "notes":          customer.notes,
        # Ubicación
        "ubigeo":         customer.ubigeo,
        "district_id":    customer.district_id,
        "province_id":    province.id   if province   else None,
        "department_id":  department.id if department else None,
        # SUNAT
        "sunat_estado":              customer.sunat_estado,
        "sunat_condicion":           customer.sunat_condicion,
        "sunat_agente_retencion":    customer.sunat_agente_retencion,
        "sunat_agente_percepcion":   customer.sunat_agente_percepcion,
        "sunat_buen_contribuyente":  customer.sunat_buen_contribuyente,
    }


def _resolve_district_by_ubigeo(db: Session, ubigeo: str) -> District | None:
    """Busca el distrito cuyo código empiece con el ubigeo de 6 dígitos."""
    return db.query(District).filter(District.code == ubigeo).first()


# ── Crear ─────────────────────────────────────────────────────────────────────

@router.post("/", response_model=CustomerResponse, status_code=status.HTTP_201_CREATED)
def create_customer(
    data: CustomerCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    validate_document(data.document_type, data.document_number)

    if data.document_number:
        existing = db.query(Customer).filter(
            Customer.company_id == current_user.company_id,
            Customer.document_number == data.document_number,
        ).first()
        if existing:
            raise HTTPException(status_code=400, detail="Ese documento ya existe en tu empresa")

    # Resolver district_id desde ubigeo si no viene explícito
    district_id = data.district_id
    if not district_id and data.ubigeo:
        district = _resolve_district_by_ubigeo(db, data.ubigeo)
        if district:
            district_id = district.id

    customer = Customer(
        company_id      = current_user.company_id,
        full_name       = data.full_name,
        business_name   = data.business_name,
        document_type   = data.document_type,
        document_number = data.document_number,
        phone           = data.phone,
        email           = data.email,
        address         = data.address,
        notes           = data.notes,
        ubigeo          = data.ubigeo,
        district_id     = district_id,
        sunat_estado             = data.sunat_estado,
        sunat_condicion          = data.sunat_condicion,
        sunat_agente_retencion   = data.sunat_agente_retencion,
        sunat_agente_percepcion  = data.sunat_agente_percepcion,
        sunat_buen_contribuyente = data.sunat_buen_contribuyente,
    )
    db.add(customer)
    db.commit()
    db.refresh(customer)
    return _build_response(customer)


# ── Listar ────────────────────────────────────────────────────────────────────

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
        province   = customer.district.province            if customer.district else None
        department = customer.district.province.department if customer.district else None
        results.append({
            "id":               customer.id,
            "full_name":        customer.full_name,
            "business_name":    customer.business_name,
            "document_type":    customer.document_type,
            "document_type_name": doc_type.name if doc_type else customer.document_type,
            "document_number":  customer.document_number,
            "phone":            customer.phone,
            "email":            customer.email,
            "address":          customer.address,
            "ubigeo":           customer.ubigeo,
            "district_id":      customer.district_id,
            "district_name":    customer.district.name          if customer.district else None,
            "province_name":    province.name                   if province          else None,
            "department_name":  department.name                 if department        else None,
            "province_id":      province.id                     if province          else None,
            "department_id":    department.id                   if department        else None,
            # SUNAT
            "sunat_estado":              customer.sunat_estado,
            "sunat_condicion":           customer.sunat_condicion,
            "sunat_agente_retencion":    customer.sunat_agente_retencion,
            "sunat_agente_percepcion":   customer.sunat_agente_percepcion,
            "sunat_buen_contribuyente":  customer.sunat_buen_contribuyente,
        })
    return results


# ── Obtener uno ───────────────────────────────────────────────────────────────

@router.get("/{customer_id}", response_model=CustomerResponse)
def get_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    customer = db.query(Customer).filter(
        Customer.id == customer_id,
        Customer.company_id == current_user.company_id,
    ).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    return _build_response(customer)


# ── Actualizar ────────────────────────────────────────────────────────────────

@router.put("/{customer_id}", response_model=CustomerResponse)
def update_customer(
    customer_id: int,
    data: CustomerUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    validate_document(data.document_type, data.document_number)

    customer = db.query(Customer).filter(
        Customer.id == customer_id,
        Customer.company_id == current_user.company_id,
    ).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")

    if data.document_number:
        existing = db.query(Customer).filter(
            Customer.company_id == current_user.company_id,
            Customer.document_number == data.document_number,
            Customer.id != customer_id,
        ).first()
        if existing:
            raise HTTPException(status_code=400, detail="Ese documento ya existe en tu empresa")

    # Resolver district_id desde ubigeo si no viene explícito
    district_id = data.district_id
    if not district_id and data.ubigeo:
        district = _resolve_district_by_ubigeo(db, data.ubigeo)
        if district:
            district_id = district.id

    customer.full_name       = data.full_name
    customer.business_name   = data.business_name
    customer.document_type   = data.document_type
    customer.document_number = data.document_number
    customer.phone           = data.phone
    customer.email           = data.email
    customer.address         = data.address
    customer.notes           = data.notes
    customer.ubigeo          = data.ubigeo
    customer.district_id     = district_id
    customer.sunat_estado             = data.sunat_estado
    customer.sunat_condicion          = data.sunat_condicion
    customer.sunat_agente_retencion   = data.sunat_agente_retencion
    customer.sunat_agente_percepcion  = data.sunat_agente_percepcion
    customer.sunat_buen_contribuyente = data.sunat_buen_contribuyente

    db.commit()
    db.refresh(customer)
    return _build_response(customer)


# ── Eliminar ──────────────────────────────────────────────────────────────────

@router.delete("/{customer_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_customer(
    customer_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    customer = db.query(Customer).filter(
        Customer.id == customer_id,
        Customer.company_id == current_user.company_id,
    ).first()
    if not customer:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")
    db.delete(customer)
    db.commit()