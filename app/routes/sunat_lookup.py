"""
app/routes/sunat_lookup.py
Consulta DNI, RUC y tipo de cambio USD/PEN via peruapi.com
Token configurado en .env: PERUAPI_TOKEN
"""
import os
from datetime import date

import httpx
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.database import get_db
from app.models.exchange_rate import ExchangeRate
from app.models.location import District
from app.models.user import User

router = APIRouter(prefix="/sunat", tags=["SUNAT Lookup"])

BASE_URL = "https://peruapi.com/api"


def _token() -> str:
    token = os.getenv("PERUAPI_TOKEN", "")
    if not token:
        raise HTTPException(status_code=503, detail="PERUAPI_TOKEN no configurado en .env")
    return token


def _resolve_district(db: Session, ubigeo: str) -> District | None:
    return db.query(District).filter(District.code == ubigeo).first()


# ── DNI ───────────────────────────────────────────────────────────────────────

@router.get("/dni/{dni}")
async def consultar_dni(
    dni: str,
    current_user: User = Depends(get_current_user),
):
    if not dni.isdigit() or len(dni) != 8:
        raise HTTPException(status_code=400, detail="DNI debe tener exactamente 8 dígitos")

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(f"{BASE_URL}/dni/{dni}", params={"api_token": _token()})

    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail="Error al consultar DNI en peruapi.com")

    data = resp.json()
    if str(data.get("code")) != "200" or data.get("mensaje") != "OK":
        raise HTTPException(status_code=404, detail="DNI no encontrado")

    return {
        "dni":              data.get("dni"),
        "nombres":          data.get("nombres"),
        "apellido_paterno": data.get("apellido_paterno"),
        "apellido_materno": data.get("apellido_materno"),
        "full_name": (
            f"{data.get('apellido_paterno', '')} "
            f"{data.get('apellido_materno', '')} "
            f"{data.get('nombres', '')}"
        ).strip(),
    }


# ── RUC ───────────────────────────────────────────────────────────────────────

@router.get("/ruc/{ruc}")
async def consultar_ruc(
    ruc: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    if not ruc.isdigit() or len(ruc) != 11:
        raise HTTPException(status_code=400, detail="RUC debe tener exactamente 11 dígitos")

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(f"{BASE_URL}/ruc/{ruc}", params={"api_token": _token()})

    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail="Error al consultar RUC en peruapi.com")

    data = resp.json()
    if str(data.get("code")) != "200" or data.get("mensaje") != "OK":
        raise HTTPException(status_code=404, detail="RUC no encontrado")

    # Resolver ubigeo → district_id
    ubigeo        = data.get("ubigeo")
    district_id   = None
    province_id   = None
    department_id = None

    if ubigeo:
        district = _resolve_district(db, ubigeo)
        if district:
            district_id   = district.id
            province_id   = district.province.id
            department_id = district.province.department.id

    return {
        "ruc":          data.get("ruc"),
        "razon_social": data.get("razon_social"),
        "direccion":    data.get("direccion"),
        "ubigeo":         ubigeo,
        "departamento":   data.get("departamento"),
        "provincia":      data.get("provincia"),
        "distrito":       data.get("distrito"),
        "district_id":    district_id,
        "province_id":    province_id,
        "department_id":  department_id,
        "estado":    data.get("estado"),
        "condicion": data.get("condicion"),
        "agente_de_retencion":              data.get("agente_de_retencion",   False),
        "agente_de_percepcion":             data.get("agente_de_percepcion",  False),
        "agente_de_percepcion_combustible": data.get("agente_de_percepcion_combustible", False),
        "buen_contribuyente":               data.get("buen_contribuyente",    False),
        "fecha_actualizacion":              data.get("fecha_actualizacion"),
    }


# ── Tipo de cambio ─────────────────────────────────────────────────────────────

@router.get("/tipo-cambio")
async def consultar_tipo_cambio(
    fecha: str | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    target_date = date.fromisoformat(fecha) if fecha else date.today()

    existing = db.query(ExchangeRate).filter(
        ExchangeRate.date == target_date,
        ExchangeRate.currency == "USD",
    ).first()
    if existing:
        return {
            "fecha":    str(existing.date),
            "compra":   float(existing.buy_rate),
            "venta":    float(existing.sell_rate),
            "fuente":   existing.source,
            "guardado": True,
            "message":  "Dato ya existía en BD",
        }

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(
            f"{BASE_URL}/tipo_cambio",
            params={"fecha": target_date.isoformat(), "api_token": _token()}
        )

    if resp.status_code != 200:
        raise HTTPException(status_code=502, detail="Error al consultar tipo de cambio")

    data = resp.json()
    if str(data.get("code")) != "200":
        raise HTTPException(
            status_code=404,
            detail=f"No hay tipo de cambio para {target_date}. Puede ser día no hábil."
        )

    rate = ExchangeRate(
        date=target_date, currency="USD",
        buy_rate=float(data["compra"]), sell_rate=float(data["venta"]),
        source="SUNAT/peruapi",
    )
    db.add(rate)
    db.commit()
    db.refresh(rate)

    return {
        "fecha":    str(rate.date),
        "compra":   float(rate.buy_rate),
        "venta":    float(rate.sell_rate),
        "fuente":   rate.source,
        "guardado": True,
        "message":  "Tipo de cambio guardado correctamente",
    }