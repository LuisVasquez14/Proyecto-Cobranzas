from pydantic import BaseModel


class CurrencySummary(BaseModel):
    code: str
    symbol: str
    por_cobrar: float
    vencido: float
    pagado: float


class DashboardSummary(BaseModel):
    resumen_monedas: list[CurrencySummary]
    clientes_con_deuda: int
    deudas_pendientes: int
    deudas_vencidas: int
    # Campos legacy (solo PEN) para compatibilidad
    total_por_cobrar: float
    total_vencido: float
    total_pagado: float