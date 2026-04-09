from datetime import date
from decimal import Decimal

from sqlalchemy.orm import Session

from app.models.currency import Currency
from app.models.debt import Debt
from app.models.payment import Payment


def get_dashboard_summary(db: Session, company_id: int) -> dict:
    rows = (
        db.query(Debt, Currency)
        .outerjoin(Currency, Currency.id == Debt.currency_id)
        .filter(Debt.company_id == company_id)
        .all()
    )

    # Agrupar totales por moneda: { "PEN": {"symbol": "S/", "por_cobrar": 0, "vencido": 0, "pagado": 0} }
    totales_por_moneda = {}
    clientes_con_deuda_set = set()
    deudas_pendientes = 0
    deudas_vencidas = 0

    for debt, currency in rows:
        code   = currency.code   if currency else "PEN"
        symbol = currency.symbol if currency else "S/"

        if code not in totales_por_moneda:
            totales_por_moneda[code] = {
                "symbol": symbol,
                "por_cobrar": Decimal("0.00"),
                "vencido":    Decimal("0.00"),
                "pagado":     Decimal("0.00"),
            }

        pending = Decimal(str(debt.pending_amount))
        total   = Decimal(str(debt.total_amount))

        clientes_con_deuda_set.add(debt.customer_id)
        totales_por_moneda[code]["por_cobrar"] += pending
        totales_por_moneda[code]["pagado"]     += total - pending

        if pending > Decimal("0.00"):
            if debt.due_date < date.today():
                totales_por_moneda[code]["vencido"] += pending
                deudas_vencidas += 1
            else:
                deudas_pendientes += 1

    # Convertir Decimal → float para la respuesta
    resumen_monedas = []
    for code, vals in totales_por_moneda.items():
        resumen_monedas.append({
            "code":        code,
            "symbol":      vals["symbol"],
            "por_cobrar":  float(vals["por_cobrar"]),
            "vencido":     float(vals["vencido"]),
            "pagado":      float(vals["pagado"]),
        })

    return {
        "resumen_monedas":    resumen_monedas,       # lista por moneda
        "clientes_con_deuda": len(clientes_con_deuda_set),
        "deudas_pendientes":  deudas_pendientes,
        "deudas_vencidas":    deudas_vencidas,
        # Totales legacy en PEN para no romper nada (suma solo PEN)
        "total_por_cobrar": float(
            next((v["por_cobrar"] for k, v in totales_por_moneda.items() if k == "PEN"), Decimal("0.00"))
        ),
        "total_vencido": float(
            next((v["vencido"] for k, v in totales_por_moneda.items() if k == "PEN"), Decimal("0.00"))
        ),
        "total_pagado": float(
            next((v["pagado"] for k, v in totales_por_moneda.items() if k == "PEN"), Decimal("0.00"))
        ),
    }