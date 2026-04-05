from datetime import date
from decimal import Decimal

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.debt import Debt
from app.models.payment import Payment


def get_dashboard_summary(db: Session, company_id: int) -> dict:
    debts = db.query(Debt).filter(Debt.company_id == company_id).all()

    total_por_cobrar = Decimal("0.00")
    total_vencido = Decimal("0.00")
    total_pagado = Decimal("0.00")
    clientes_con_deuda_set = set()
    deudas_pendientes = 0
    deudas_vencidas = 0

    for debt in debts:
        pending = Decimal(str(debt.pending_amount))
        total = Decimal(str(debt.total_amount))

        clientes_con_deuda_set.add(debt.customer_id)

        total_por_cobrar += pending
        total_pagado += total - pending

        if pending > 0:
            if debt.due_date < date.today():
                total_vencido += pending
                deudas_vencidas += 1
            else:
                deudas_pendientes += 1

    return {
        "total_por_cobrar": float(total_por_cobrar),
        "total_vencido": float(total_vencido),
        "total_pagado": float(total_pagado),
        "clientes_con_deuda": len(clientes_con_deuda_set),
        "deudas_pendientes": deudas_pendientes,
        "deudas_vencidas": deudas_vencidas,
    }