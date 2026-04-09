from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.database import get_db
from app.models.currency import Currency
from app.models.customer import Customer
from app.models.debt import Debt
from app.models.debt_concept import DebtConcept
from app.models.payment import Payment
from app.models.user import User
from app.schemas.dashboard import DashboardSummary
from app.schemas.debt import DebtResponse
from app.schemas.payment import PaymentResponse
from app.services.dashboard_service import get_dashboard_summary
from app.services.debt_service import update_status

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummary)
def dashboard_summary(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return get_dashboard_summary(db, current_user.company_id)


@router.get("/latest-payments", response_model=list[PaymentResponse])
def latest_payments(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    payments = (
        db.query(Payment)
        .join(Debt, Debt.id == Payment.debt_id)
        .filter(Debt.company_id == current_user.company_id)
        .order_by(Payment.id.desc())
        .limit(5)
        .all()
    )
    return payments


@router.get("/latest-debts", response_model=list[DebtResponse])
def latest_debts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rows = (
        db.query(Debt, Customer, DebtConcept, Currency)
        .join(Customer, Customer.id == Debt.customer_id)
        .join(DebtConcept, DebtConcept.id == Debt.concept_id)
        .outerjoin(Currency, Currency.id == Debt.currency_id)   # ← NUEVO
        .filter(Debt.company_id == current_user.company_id)
        .order_by(Debt.id.desc())
        .limit(5)
        .all()
    )

    results = []
    for debt, customer, concept, currency in rows:
        update_status(debt)
        results.append({
            "id": debt.id,
            "company_id": debt.company_id,
            "customer_id": debt.customer_id,
            "customer_name": customer.full_name,        # ← nombre real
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
        })

    db.commit()
    return results