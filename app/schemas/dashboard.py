from pydantic import BaseModel


class DashboardSummary(BaseModel):
    total_por_cobrar: float
    total_vencido: float
    total_pagado: float
    clientes_con_deuda: int
    deudas_pendientes: int
    deudas_vencidas: int