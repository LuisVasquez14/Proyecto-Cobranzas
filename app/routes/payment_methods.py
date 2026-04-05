from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.database import get_db
from app.models.payment_method import PaymentMethod
from app.models.user import User
from app.schemas.payment_method import PaymentMethodCreate, PaymentMethodResponse

router = APIRouter(prefix="/payment-methods", tags=["Payment Methods"])


@router.post("/", response_model=PaymentMethodResponse, status_code=status.HTTP_201_CREATED)
def create_payment_method(
    data: PaymentMethodCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    name = data.name.strip()

    if not name:
        raise HTTPException(status_code=400, detail="El nombre es obligatorio")

    existing = (
        db.query(PaymentMethod)
        .filter(
            PaymentMethod.company_id == current_user.company_id,
            PaymentMethod.name == name,
        )
        .first()
    )

    if existing:
        raise HTTPException(status_code=400, detail="Ese método de pago ya existe")

    item = PaymentMethod(
        company_id=current_user.company_id,
        name=name,
        description=data.description,
    )

    db.add(item)
    db.commit()
    db.refresh(item)
    return item


@router.get("/", response_model=list[PaymentMethodResponse])
def list_payment_methods(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items = (
        db.query(PaymentMethod)
        .filter(PaymentMethod.company_id == current_user.company_id)
        .order_by(PaymentMethod.name.asc())
        .all()
    )
    return items