from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.core.deps import get_current_user
from app.db.database import get_db
from app.models.customer import Customer
from app.models.debt import Debt
from app.models.reminder import Reminder
from app.models.user import User
from app.schemas.reminder import ReminderPreviewResponse, ReminderResponse
from app.services.reminder_service import build_reminder_message, build_whatsapp_url

router = APIRouter(prefix="/reminders", tags=["Reminders"])


@router.get("/preview/{debt_id}", response_model=ReminderPreviewResponse)
def preview_reminder(
    debt_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    debt = (
        db.query(Debt)
        .options(joinedload(Debt.concept_rel))
        .filter(
            Debt.id == debt_id,
            Debt.company_id == current_user.company_id,
        )
        .first()
    )

    if not debt:
        raise HTTPException(status_code=404, detail="Deuda no encontrada")

    customer = (
        db.query(Customer)
        .filter(
            Customer.id == debt.customer_id,
            Customer.company_id == current_user.company_id,
        )
        .first()
    )

    if not customer:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")

    if not customer.phone:
        raise HTTPException(status_code=400, detail="El cliente no tiene teléfono registrado")

    message = build_reminder_message(customer, debt)
    whatsapp_url = build_whatsapp_url(customer.phone, message)

    return {
        "debt_id": debt.id,
        "customer_id": customer.id,
        "phone": customer.phone,
        "message": message,
        "whatsapp_url": whatsapp_url,
    }


@router.post("/send/{debt_id}", response_model=ReminderResponse, status_code=status.HTTP_201_CREATED)
def send_reminder(
    debt_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    debt = (
        db.query(Debt)
        .options(joinedload(Debt.concept_rel))
        .filter(
            Debt.id == debt_id,
            Debt.company_id == current_user.company_id,
        )
        .first()
    )

    if not debt:
        raise HTTPException(status_code=404, detail="Deuda no encontrada")

    customer = (
        db.query(Customer)
        .filter(
            Customer.id == debt.customer_id,
            Customer.company_id == current_user.company_id,
        )
        .first()
    )

    if not customer:
        raise HTTPException(status_code=404, detail="Cliente no encontrado")

    if not customer.phone:
        raise HTTPException(status_code=400, detail="El cliente no tiene teléfono registrado")

    message = build_reminder_message(customer, debt)

    reminder = Reminder(
        debt_id=debt.id,
        customer_id=customer.id,
        created_by=current_user.id,
        channel="whatsapp",
        message=message,
        status="generated",
    )

    db.add(reminder)
    db.commit()
    db.refresh(reminder)

    return reminder


@router.get("/", response_model=list[ReminderResponse])
def list_reminders(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    reminders = (
        db.query(Reminder)
        .join(Debt, Debt.id == Reminder.debt_id)
        .filter(Debt.company_id == current_user.company_id)
        .order_by(Reminder.id.desc())
        .all()
    )

    return reminders