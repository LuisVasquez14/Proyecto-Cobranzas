import os
from datetime import date, datetime

import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.database import get_db
from app.models.exchange_rate import ExchangeRate
from app.models.user import User
from app.schemas.exchange_rate import ExchangeRateCreate, ExchangeRateResponse, ExchangeRateUpdate

router = APIRouter(prefix="/exchange-rates", tags=["Exchange Rates"])

# ── Fuentes externas ──────────────────────────────────────────────────────────
# USD/PEN: SBS pública (misma fuente que SUNAT), sin token, sin registro
EXCHANGERATE_URL = "https://api.exchangerate-api.com/v4/latest/{from_code}"  # EUR y otros


# ── Helper: obtener o crear tipo de cambio del día ───────────────────────────

def get_or_fetch_rate(db: Session, currency: str, for_date: date) -> ExchangeRate | None:
    """
    Busca en BD el tipo de cambio para la moneda y fecha dada.
    Si no existe, lo descarga automáticamente desde la fuente correspondiente.
    Retorna None si no se pudo obtener.
    """
    existing = (
        db.query(ExchangeRate)
        .filter(ExchangeRate.date == for_date, ExchangeRate.currency == currency.upper())
        .first()
    )
    if existing:
        return existing

    # No existe → intentar descarga automática solo para hoy
    if for_date == date.today():
        try:
            import asyncio
            rate = asyncio.run(_fetch_and_save(db, currency.upper(), for_date))
            return rate
        except Exception:
            return None

    return None


# ── Fetch externo (async) ─────────────────────────────────────────────
async def _fetch_sunat(for_date: date) -> dict:
    """
    Obtiene el TC USD/PEN desde peruapi.com (fuente: SUNAT oficial).
    Token configurado en PERUAPI_TOKEN del .env
    """
    token = os.getenv("PERUAPI_TOKEN", "")
    if not token:
        raise ValueError("PERUAPI_TOKEN no configurado en .env")

    url = "https://peruapi.com/api/tipo_cambio"
    params = {"fecha": for_date.isoformat(), "api_token": token}

    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        data = resp.json()

    if str(data.get("code")) != "200":
        raise ValueError(
            f"peruapi.com: {data.get('mensaje', 'Sin datos para ' + str(for_date))}. "
            "Puede ser día no hábil."
        )

    return {
        "buy_rate":  float(data["compra"]),
        "sell_rate": float(data["venta"]),
        "source":    "SUNAT/peruapi",
    }

      


async def _fetch_exchangerate(currency: str) -> dict:
    """Consulta exchangerate-api.com para EUR y otras monedas (vs PEN)."""
    url = EXCHANGERATE_URL.format(from_code=currency)
    async with httpx.AsyncClient(timeout=10.0) as client:
        resp = await client.get(url)
        resp.raise_for_status()
        data = resp.json()

    rate = data["rates"].get("PEN")
    if not rate:
        raise ValueError(f"No se encontró PEN en la respuesta para {currency}")

    # exchangerate-api no distingue compra/venta — usamos el mismo valor
    return {
        "buy_rate":  float(rate),
        "sell_rate": float(rate),
        "source":    "exchangerate-api",
    }


async def _fetch_and_save(db: Session, currency: str, for_date: date) -> ExchangeRate:
    """Descarga el tipo de cambio y lo guarda en BD."""
    if currency == "USD":
        rate_data = await _fetch_sunat(for_date)
    else:
        rate_data = await _fetch_exchangerate(currency)

    rate = ExchangeRate(
        date=for_date,
        currency=currency,
        buy_rate=rate_data["buy_rate"],
        sell_rate=rate_data["sell_rate"],
        source=rate_data["source"],
    )
    db.add(rate)
    db.commit()
    db.refresh(rate)
    return rate


# ── CRUD endpoints ────────────────────────────────────────────────────────────

@router.get("/", response_model=list[ExchangeRateResponse])
def list_exchange_rates(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Lista todos los tipos de cambio registrados, del más reciente al más antiguo."""
    return (
        db.query(ExchangeRate)
        .order_by(ExchangeRate.date.desc(), ExchangeRate.currency)
        .all()
    )


@router.get("/today", response_model=list[ExchangeRateResponse])
async def get_today_rates(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Retorna los tipos de cambio de hoy.
    Si no existen, los descarga automáticamente desde SUNAT/exchangerate-api.
    """
    today = date.today()
    existing = (
        db.query(ExchangeRate)
        .filter(ExchangeRate.date == today)
        .all()
    )
    if existing:
        return existing

    # Descargar USD (SUNAT) y EUR (exchangerate-api) automáticamente
    results = []
    for currency in ["USD", "EUR"]:
        try:
            rate = await _fetch_and_save(db, currency, today)
            results.append(rate)
        except Exception as e:
            # No bloquear si una falla — continuar con la siguiente
            print(f"[exchange_rates] No se pudo obtener {currency}: {e}")

    return results


@router.get("/date/{rate_date}", response_model=list[ExchangeRateResponse])
async def get_rates_by_date(
    rate_date: date,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Retorna los tipos de cambio de una fecha específica."""
    rates = (
        db.query(ExchangeRate)
        .filter(ExchangeRate.date == rate_date)
        .all()
    )
    if not rates and rate_date == date.today():
        # Si es hoy y no hay datos, descargar
        return await get_today_rates(db=db, current_user=current_user)
    return rates


@router.get("/{currency}/date/{rate_date}", response_model=ExchangeRateResponse)
async def get_rate_for_currency_and_date(
    currency: str,
    rate_date: date,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Retorna el tipo de cambio de una moneda específica en una fecha.
    Si no existe y es hoy, lo descarga automáticamente.
    """
    currency = currency.upper()
    rate = (
        db.query(ExchangeRate)
        .filter(ExchangeRate.date == rate_date, ExchangeRate.currency == currency)
        .first()
    )

    if not rate:
        if rate_date == date.today():
            try:
                rate = await _fetch_and_save(db, currency, rate_date)
            except Exception as e:
                raise HTTPException(
                    status_code=503,
                    detail=f"No se pudo obtener el tipo de cambio de {currency}: {e}"
                )
        else:
            raise HTTPException(
                status_code=404,
                detail=f"No hay tipo de cambio registrado para {currency} en {rate_date}. Regístralo manualmente."
            )

    return rate


@router.post("/", response_model=ExchangeRateResponse, status_code=status.HTTP_201_CREATED)
def create_exchange_rate(
    data: ExchangeRateCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Registra manualmente un tipo de cambio para una fecha y moneda."""
    existing = (
        db.query(ExchangeRate)
        .filter(
            ExchangeRate.date == data.date,
            ExchangeRate.currency == data.currency.upper(),
        )
        .first()
    )
    if existing:
        raise HTTPException(
            status_code=400,
            detail=f"Ya existe un tipo de cambio para {data.currency.upper()} en {data.date}. Usa el endpoint de edición."
        )

    rate = ExchangeRate(
        date=data.date,
        currency=data.currency.upper(),
        buy_rate=data.buy_rate,
        sell_rate=data.sell_rate,
        source=data.source,
    )
    db.add(rate)
    db.commit()
    db.refresh(rate)
    return rate


@router.put("/{rate_id}", response_model=ExchangeRateResponse)
def update_exchange_rate(
    rate_id: int,
    data: ExchangeRateUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Edita compra/venta de un tipo de cambio existente."""
    rate = db.query(ExchangeRate).filter(ExchangeRate.id == rate_id).first()
    if not rate:
        raise HTTPException(status_code=404, detail="Tipo de cambio no encontrado")

    rate.buy_rate  = data.buy_rate
    rate.sell_rate = data.sell_rate
    if data.source:
        rate.source = data.source

    db.commit()
    db.refresh(rate)
    return rate


@router.delete("/{rate_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_exchange_rate(
    rate_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    rate = db.query(ExchangeRate).filter(ExchangeRate.id == rate_id).first()
    if not rate:
        raise HTTPException(status_code=404, detail="Tipo de cambio no encontrado")
    db.delete(rate)
    db.commit()


# ── Endpoint de fetch manual (botón "Consultar SUNAT hoy") ───────────────────

@router.post("/fetch-today", response_model=list[ExchangeRateResponse])
async def fetch_today_from_sources(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Fuerza la descarga del tipo de cambio de hoy desde SUNAT y exchangerate-api,
    actualizando los valores si ya existían.
    """
    today = date.today()
    results = []

    for currency in ["USD", "EUR"]:
        try:
            if currency == "USD":
                rate_data = await _fetch_sunat(today)   # peruapi.com → SUNAT
            else:
                rate_data = await _fetch_exchangerate(currency)  # exchangerate-api

            existing = (
                db.query(ExchangeRate)
                .filter(ExchangeRate.date == today, ExchangeRate.currency == currency)
                .first()
            )

            if existing:
                existing.buy_rate  = rate_data["buy_rate"]
                existing.sell_rate = rate_data["sell_rate"]
                existing.source    = rate_data["source"]
                db.commit()
                db.refresh(existing)
                results.append(existing)
            else:
                rate = ExchangeRate(
                    date=today,
                    currency=currency,
                    buy_rate=rate_data["buy_rate"],
                    sell_rate=rate_data["sell_rate"],
                    source=rate_data["source"],
                )
                db.add(rate)
                db.commit()
                db.refresh(rate)
                results.append(rate)

        except Exception as e:
            print(f"[fetch-today] Error con {currency}: {e}")

    if not results:
        raise HTTPException(status_code=503, detail="No se pudo obtener ningún tipo de cambio")

    return results

