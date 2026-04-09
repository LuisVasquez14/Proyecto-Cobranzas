from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.database import get_db
from app.models.currency import Currency
from app.models.customer import Customer
from app.models.debt import Debt
from app.models.debt_concept import DebtConcept
from app.models.user import User
from app.schemas.debt import DebtCreate, DebtResponse
from app.services.debt_service import update_status

router = APIRouter(prefix="/debts", tags=["Debts"])


def _get_default_currency(db: Session) -> Currency | None:
    return db.query(Currency).filter(Currency.is_default == True, Currency.is_active == True).first()


def _build_debt_dict(debt: Debt, customer: Customer, concept: DebtConcept, currency: Currency | None) -> dict:
    return {
        "id": debt.id,
        "company_id": debt.company_id,
        "customer_id": debt.customer_id,
        "customer_name": customer.full_name,
        "concept_id": debt.concept_id,
        "concept_name": concept.name,
        "issue_date": debt.issue_date,
        "due_date": debt.due_date,
        "total_amount": float(debt.total_amount),
        "pending_amount": float(debt.pending_amount),
        "status": debt.status,
        "notes": debt.notes,
        "created_at": debt.created_at,
        "currency_id": currency.id if currency else None,
        "currency_code": currency.code if currency else None,
        "currency_symbol": currency.symbol if currency else None,
    }


@router.post("/", response_model=DebtResponse, status_code=status.HTTP_201_CREATED)
def create_debt(
    data: DebtCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    customer = (
        db.query(Customer)
        .filter(
            Customer.id == data.customer_id,
            Customer.company_id == current_user.company_id,
        )
        .first()
    )
    if not customer:
        raise HTTPException(status_code=404, detail="Cliente no válido")

    concept = (
        db.query(DebtConcept)
        .filter(
            DebtConcept.id == data.concept_id,
            DebtConcept.company_id == current_user.company_id,
        )
        .first()
    )
    if not concept:
        raise HTTPException(status_code=404, detail="Concepto no válido")

    if data.due_date < data.issue_date:
        raise HTTPException(status_code=400, detail="Fecha de vencimiento inválida")

    # Resolver moneda: usar la enviada o caer al default
    if data.currency_id:
        currency = db.query(Currency).filter(
            Currency.id == data.currency_id, Currency.is_active == True
        ).first()
        if not currency:
            raise HTTPException(status_code=404, detail="Moneda no válida")
    else:
        currency = _get_default_currency(db)

    debt = Debt(
        company_id=current_user.company_id,
        customer_id=data.customer_id,
        concept_id=data.concept_id,
        currency_id=currency.id if currency else None,
        issue_date=data.issue_date,
        due_date=data.due_date,
        total_amount=data.total_amount,
        pending_amount=data.total_amount,
        status="pendiente",
        notes=data.notes,
    )

    db.add(debt)
    db.commit()
    db.refresh(debt)

    return _build_debt_dict(debt, customer, concept, currency)


@router.get("/", response_model=list[DebtResponse])
def list_debts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(Debt, Customer, DebtConcept, Currency)
        .join(Customer, Customer.id == Debt.customer_id)
        .join(DebtConcept, DebtConcept.id == Debt.concept_id)
        .outerjoin(Currency, Currency.id == Debt.currency_id)
        .filter(Debt.company_id == current_user.company_id)
        .order_by(Debt.id.desc())
        .all()
    )

    results = []
    for debt, customer, concept, currency in rows:
        update_status(debt)
        results.append(_build_debt_dict(debt, customer, concept, currency))

    db.commit()
    return results


@router.get("/{debt_id}", response_model=DebtResponse)
def get_debt(
    debt_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    row = (
        db.query(Debt, Customer, DebtConcept, Currency)
        .join(Customer, Customer.id == Debt.customer_id)
        .join(DebtConcept, DebtConcept.id == Debt.concept_id)
        .outerjoin(Currency, Currency.id == Debt.currency_id)
        .filter(
            Debt.id == debt_id,
            Debt.company_id == current_user.company_id,
        )
        .first()
    )

    if not row:
        raise HTTPException(status_code=404, detail="Deuda no encontrada")

    debt, customer, concept, currency = row
    update_status(debt)
    db.commit()

    return _build_debt_dict(debt, customer, concept, currency)