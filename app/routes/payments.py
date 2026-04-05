from decimal import Decimal
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.database import get_db
from app.models.customer import Customer
from app.models.debt import Debt
from app.models.debt_concept import DebtConcept
from app.models.payment import Payment
from app.models.payment_method import PaymentMethod
from app.models.user import User
from app.schemas.payment import PaymentCreate, PaymentResponse
from app.services.debt_service import update_status

router = APIRouter(prefix="/payments", tags=["Payments"])


@router.post("/debts/{debt_id}", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
def create_payment(
    debt_id: int,
    data: PaymentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    row = (
        db.query(Debt, DebtConcept)
        .join(DebtConcept, DebtConcept.id == Debt.concept_id)
        .filter(
            Debt.id == debt_id,
            Debt.company_id == current_user.company_id,
        )
        .first()
    )

    if not row:
        raise HTTPException(status_code=404, detail="Deuda no encontrada")

    debt, concept = row

    payment_method = None
    if data.payment_method_id:
        payment_method = (
            db.query(PaymentMethod)
            .filter(
                PaymentMethod.id == data.payment_method_id,
                PaymentMethod.company_id == current_user.company_id,
            )
            .first()
        )

        if not payment_method:
            raise HTTPException(status_code=404, detail="Método de pago no válido")

    amount = Decimal(str(data.amount))
    pending = Decimal(str(debt.pending_amount))

    if amount <= Decimal("0.00"):
        raise HTTPException(status_code=400, detail="El monto debe ser mayor a 0")

    if debt.status == "pagado":
        raise HTTPException(status_code=400, detail="La deuda ya está pagada")

    if amount > pending:
        raise HTTPException(
            status_code=400,
            detail=f"El pago no puede ser mayor al saldo pendiente: {pending}"
        )

    payment = Payment(
        debt_id=debt.id,
        created_by=current_user.id,
        payment_date=data.payment_date,
        amount=amount,
        payment_method_id=data.payment_method_id,
        reference=data.reference,
        notes=data.notes,
    )

    debt.pending_amount = pending - amount
    update_status(debt)

    db.add(payment)
    db.commit()
    db.refresh(payment)

    customer = (
        db.query(Customer)
        .filter(Customer.id == debt.customer_id)
        .first()
    )

    return {
        "id": payment.id,
        "debt_id": payment.debt_id,
        "created_by": payment.created_by,
        "payment_date": payment.payment_date,
        "amount": float(payment.amount),
        "payment_method_id": payment.payment_method_id,
        "payment_method_name": payment_method.name if payment_method else None,
        "reference": payment.reference,
        "notes": payment.notes,
        "customer_name": customer.full_name if customer else None,
        "debt_concept": concept.name,
        "created_at": payment.created_at,
    }


@router.get("/debts/{debt_id}", response_model=list[PaymentResponse])
def list_payments_by_debt(
    debt_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    debt = (
        db.query(Debt)
        .filter(
            Debt.id == debt_id,
            Debt.company_id == current_user.company_id,
        )
        .first()
    )

    if not debt:
        raise HTTPException(status_code=404, detail="Deuda no encontrada")

    rows = (
        db.query(Payment, Debt, Customer, DebtConcept, PaymentMethod)
        .join(Debt, Debt.id == Payment.debt_id)
        .join(Customer, Customer.id == Debt.customer_id)
        .join(DebtConcept, DebtConcept.id == Debt.concept_id)
        .outerjoin(PaymentMethod, PaymentMethod.id == Payment.payment_method_id)
        .filter(
            Payment.debt_id == debt_id,
            Debt.company_id == current_user.company_id
        )
        .order_by(Payment.id.desc())
        .all()
    )

    results = []
    for payment, debt, customer, concept, payment_method in rows:
        results.append({
            "id": payment.id,
            "debt_id": payment.debt_id,
            "created_by": payment.created_by,
            "payment_date": payment.payment_date,
            "amount": float(payment.amount),
            "payment_method_id": payment.payment_method_id,
            "payment_method_name": payment_method.name if payment_method else None,
            "reference": payment.reference,
            "notes": payment.notes,
            "customer_name": customer.full_name,
            "debt_concept": concept.name,
            "created_at": payment.created_at,
        })

    return results


@router.get("/{payment_id}", response_model=PaymentResponse)
def get_payment(
    payment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    row = (
        db.query(Payment, Debt, Customer, DebtConcept, PaymentMethod)
        .join(Debt, Debt.id == Payment.debt_id)
        .join(Customer, Customer.id == Debt.customer_id)
        .join(DebtConcept, DebtConcept.id == Debt.concept_id)
        .outerjoin(PaymentMethod, PaymentMethod.id == Payment.payment_method_id)
        .filter(
            Payment.id == payment_id,
            Debt.company_id == current_user.company_id,
        )
        .first()
    )

    if not row:
        raise HTTPException(status_code=404, detail="Pago no encontrado")

    payment, debt, customer, concept, payment_method = row

    return {
        "id": payment.id,
        "debt_id": payment.debt_id,
        "created_by": payment.created_by,
        "payment_date": payment.payment_date,
        "amount": float(payment.amount),
        "payment_method_id": payment.payment_method_id,
        "payment_method_name": payment_method.name if payment_method else None,
        "reference": payment.reference,
        "notes": payment.notes,
        "customer_name": customer.full_name,
        "debt_concept": concept.name,
        "created_at": payment.created_at,
    }