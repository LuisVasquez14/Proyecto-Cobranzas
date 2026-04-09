from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.database import get_db
from app.models.currency import Currency
from app.models.customer import Customer
from app.models.debt import Debt
from app.models.debt_concept import DebtConcept
from app.models.exchange_rate import ExchangeRate
from app.models.payment import Payment
from app.models.payment_method import PaymentMethod
from app.models.user import User
from app.schemas.payment import PaymentCreate, PaymentResponse
from app.services.debt_service import update_status

router = APIRouter(prefix="/payments", tags=["Payments"])


# ── Helper: obtener tipo de cambio venta del día ──────────────────────────────

def _get_sell_rate(db: Session, currency_code: str, for_date: date) -> Decimal | None:
    """
    Busca el tipo de cambio venta en la BD para la moneda y fecha dadas.
    Retorna None si no existe (el caller decide qué hacer).
    """
    if currency_code == "PEN":
        return Decimal("1.00")

    rate = (
        db.query(ExchangeRate)
        .filter(
            ExchangeRate.date == for_date,
            ExchangeRate.currency == currency_code.upper(),
        )
        .first()
    )
    return Decimal(str(rate.sell_rate)) if rate else None


# ── Crear pago ────────────────────────────────────────────────────────────────

@router.post("/debts/{debt_id}", response_model=PaymentResponse, status_code=status.HTTP_201_CREATED)
def create_payment(
    debt_id: int,
    data: PaymentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    # Cargar deuda con su moneda
    row = (
        db.query(Debt, DebtConcept, Currency)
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

    debt, concept, debt_currency = row
    debt_currency_code = debt_currency.code if debt_currency else "PEN"

    # Método de pago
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

    # Moneda del pago (si no se envía, se asume la misma que la deuda)
    payment_currency_code = (data.payment_currency or debt_currency_code).upper()

    amount_received = Decimal(str(data.amount))
    pending         = Decimal(str(debt.pending_amount))

    if amount_received <= Decimal("0.00"):
        raise HTTPException(status_code=400, detail="El monto debe ser mayor a 0")

    if debt.status == "pagado":
        raise HTTPException(status_code=400, detail="La deuda ya está pagada")

    # ── Lógica cross-moneda ───────────────────────────────────────────────────
    exchange_rate_used = None
    amount_in_debt_currency = amount_received   # valor que descuenta del saldo

    if payment_currency_code != debt_currency_code:
        # Ejemplo: deuda en USD, pago en PEN → necesitamos tipo de cambio venta USD
        if payment_currency_code == "PEN" and debt_currency_code != "PEN":
            # El cliente paga en PEN, la deuda es en moneda extranjera
            sell_rate = _get_sell_rate(db, debt_currency_code, data.payment_date)
            if not sell_rate:
                raise HTTPException(
                    status_code=422,
                    detail=(
                        f"No hay tipo de cambio registrado para {debt_currency_code} "
                        f"en la fecha {data.payment_date}. "
                        f"Regístralo en el maestro de tipos de cambio antes de proceder."
                    )
                )
            exchange_rate_used = sell_rate
            # Convertir: PEN recibidos ÷ tipo de cambio venta = equivalente en moneda extranjera
            amount_in_debt_currency = (amount_received / sell_rate).quantize(Decimal("0.01"))
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Conversión de {payment_currency_code} a {debt_currency_code} no soportada actualmente."
            )

    if amount_in_debt_currency > pending:
        if exchange_rate_used:
            raise HTTPException(
                status_code=400,
                detail=(
                    f"El pago en PEN (S/ {amount_received}) equivale a "
                    f"{debt_currency_code} {amount_in_debt_currency} "
                    f"(TC venta: {exchange_rate_used}), "
                    f"lo cual supera el saldo pendiente: {debt_currency_code} {pending}."
                )
            )
        else:
            raise HTTPException(
                status_code=400,
                detail=f"El pago no puede ser mayor al saldo pendiente: {pending}"
            )

    # Crear pago
    payment = Payment(
        debt_id=debt.id,
        created_by=current_user.id,
        payment_date=data.payment_date,
        amount=amount_in_debt_currency,          # siempre en moneda de la deuda
        amount_received=amount_received,         # monto real recibido (puede ser en PEN)
        payment_currency=payment_currency_code,  # moneda en que pagó el cliente
        exchange_rate=exchange_rate_used,        # TC venta usado (None si misma moneda)
        payment_method_id=data.payment_method_id,
        reference=data.reference,
        notes=data.notes,
    )

    debt.pending_amount = pending - amount_in_debt_currency
    update_status(debt)

    db.add(payment)
    db.commit()
    db.refresh(payment)

    customer = db.query(Customer).filter(Customer.id == debt.customer_id).first()

    return _build_payment_response(payment, debt_currency_code, payment_method, customer, concept)


# ── Listar pagos por deuda ────────────────────────────────────────────────────

@router.get("/debts/{debt_id}", response_model=list[PaymentResponse])
def list_payments_by_debt(
    debt_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    debt = (
        db.query(Debt)
        .filter(Debt.id == debt_id, Debt.company_id == current_user.company_id)
        .first()
    )
    if not debt:
        raise HTTPException(status_code=404, detail="Deuda no encontrada")

    debt_currency = db.query(Currency).filter(Currency.id == debt.currency_id).first()
    debt_currency_code = debt_currency.code if debt_currency else "PEN"

    rows = (
        db.query(Payment, Customer, DebtConcept, PaymentMethod)
        .join(Debt, Debt.id == Payment.debt_id)
        .join(Customer, Customer.id == Debt.customer_id)
        .join(DebtConcept, DebtConcept.id == Debt.concept_id)
        .outerjoin(PaymentMethod, PaymentMethod.id == Payment.payment_method_id)
        .filter(
            Payment.debt_id == debt_id,
            Debt.company_id == current_user.company_id,
        )
        .order_by(Payment.id.desc())
        .all()
    )

    return [
        _build_payment_response(payment, debt_currency_code, pm, customer, concept)
        for payment, customer, concept, pm in rows
    ]


# ── Obtener un pago ───────────────────────────────────────────────────────────

@router.get("/{payment_id}", response_model=PaymentResponse)
def get_payment(
    payment_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    row = (
        db.query(Payment, Debt, Customer, DebtConcept, PaymentMethod, Currency)
        .join(Debt, Debt.id == Payment.debt_id)
        .join(Customer, Customer.id == Debt.customer_id)
        .join(DebtConcept, DebtConcept.id == Debt.concept_id)
        .outerjoin(PaymentMethod, PaymentMethod.id == Payment.payment_method_id)
        .outerjoin(Currency, Currency.id == Debt.currency_id)
        .filter(Payment.id == payment_id, Debt.company_id == current_user.company_id)
        .first()
    )

    if not row:
        raise HTTPException(status_code=404, detail="Pago no encontrado")

    payment, debt, customer, concept, pm, debt_currency = row
    debt_currency_code = debt_currency.code if debt_currency else "PEN"

    return _build_payment_response(payment, debt_currency_code, pm, customer, concept)


# ── Builder de respuesta ──────────────────────────────────────────────────────

def _build_payment_response(payment, debt_currency_code, payment_method, customer, concept) -> dict:
    return {
        "id":                  payment.id,
        "debt_id":             payment.debt_id,
        "created_by":          payment.created_by,
        "payment_date":        payment.payment_date,
        "amount":              float(payment.amount),
        "amount_received":     float(payment.amount_received) if payment.amount_received else float(payment.amount),
        "payment_currency":    payment.payment_currency or debt_currency_code,
        "exchange_rate":       float(payment.exchange_rate) if payment.exchange_rate else None,
        "debt_currency_code":  debt_currency_code,
        "payment_method_id":   payment.payment_method_id,
        "payment_method_name": payment_method.name if payment_method else None,
        "reference":           payment.reference,
        "notes":               payment.notes,
        "customer_name":       customer.full_name if customer else None,
        "debt_concept":        concept.name if concept else None,
        "created_at":          payment.created_at,
    }