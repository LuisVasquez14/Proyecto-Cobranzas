from datetime import date
from decimal import Decimal

from app.models.debt import Debt


def update_status(debt: Debt):
    if Decimal(str(debt.pending_amount)) <= Decimal("0.00"):
        debt.pending_amount = Decimal("0.00")
        debt.status = "pagado"
    elif debt.due_date < date.today():
        debt.status = "vencido"
    elif debt.pending_amount < debt.total_amount:
        debt.status = "parcialmente_pagado"
    else:
        debt.status = "pendiente"