import httpx
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.database import get_db
from app.models.currency import Currency
from app.models.user import User
from app.schemas.currency import CurrencyCreate, CurrencyResponse, CurrencyUpdate

router = APIRouter(prefix="/currencies", tags=["Currencies"])

# ── Monedas predefinidas para seed inicial ──────────────────────────────────
DEFAULT_CURRENCIES = [
    {"code": "PEN", "name": "Sol peruano", "symbol": "S/", "is_default": True},
    {"code": "USD", "name": "Dólar estadounidense", "symbol": "$", "is_default": False},
    {"code": "EUR", "name": "Euro", "symbol": "€", "is_default": False},
]


# ── CRUD ────────────────────────────────────────────────────────────────────

@router.get("/", response_model=list[CurrencyResponse])
def list_currencies(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    return db.query(Currency).filter(Currency.is_active == True).order_by(Currency.id).all()


@router.get("/all", response_model=list[CurrencyResponse])
def list_all_currencies(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Incluye monedas inactivas (para administración)."""
    return db.query(Currency).order_by(Currency.id).all()


@router.post("/", response_model=CurrencyResponse, status_code=status.HTTP_201_CREATED)
def create_currency(
    data: CurrencyCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    existing = db.query(Currency).filter(Currency.code == data.code.upper()).first()
    if existing:
        raise HTTPException(status_code=400, detail="Ya existe una moneda con ese código")

    # Si se marca como default, quitar el default anterior
    if data.is_default:
        db.query(Currency).filter(Currency.is_default == True).update({"is_default": False})

    currency = Currency(
        code=data.code.upper(),
        name=data.name,
        symbol=data.symbol,
        is_active=data.is_active,
        is_default=data.is_default,
    )
    db.add(currency)
    db.commit()
    db.refresh(currency)
    return currency


@router.put("/{currency_id}", response_model=CurrencyResponse)
def update_currency(
    currency_id: int,
    data: CurrencyUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    currency = db.query(Currency).filter(Currency.id == currency_id).first()
    if not currency:
        raise HTTPException(status_code=404, detail="Moneda no encontrada")

    # Si se pone como default, quitar el anterior
    if data.is_default:
        db.query(Currency).filter(Currency.is_default == True).update({"is_default": False})

    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(currency, field, value)

    db.commit()
    db.refresh(currency)
    return currency


@router.delete("/{currency_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_currency(
    currency_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    currency = db.query(Currency).filter(Currency.id == currency_id).first()
    if not currency:
        raise HTTPException(status_code=404, detail="Moneda no encontrada")
    if currency.is_default:
        raise HTTPException(status_code=400, detail="No puedes eliminar la moneda por defecto")
    db.delete(currency)
    db.commit()


# ── Tipo de cambio en tiempo real (exchangerate-api.com — free tier) ────────

@router.get("/exchange-rate/{from_code}/{to_code}")
async def get_exchange_rate(
    from_code: str,
    to_code: str,
    current_user: User = Depends(get_current_user),
):
    """
    Retorna el tipo de cambio entre dos monedas usando la API pública
    de exchangerate-api.com (free tier, sin API key).
    Ejemplo: GET /currencies/exchange-rate/USD/PEN
    """
    from_code = from_code.upper()
    to_code = to_code.upper()

    if from_code == to_code:
        return {"from": from_code, "to": to_code, "rate": 1.0}

    url = f"https://api.exchangerate-api.com/v4/latest/{from_code}"

    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(url)
            response.raise_for_status()
            data = response.json()
    except httpx.HTTPError:
        raise HTTPException(
            status_code=503,
            detail="No se pudo obtener el tipo de cambio. Intenta más tarde."
        )

    rates = data.get("rates", {})
    rate = rates.get(to_code)

    if rate is None:
        raise HTTPException(status_code=404, detail=f"Moneda destino '{to_code}' no encontrada")

    return {
        "from": from_code,
        "to": to_code,
        "rate": rate,
        "date": data.get("date"),
    }


# ── Seed inicial de monedas ─────────────────────────────────────────────────

@router.post("/seed", status_code=status.HTTP_201_CREATED)
def seed_currencies(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Inserta las monedas predefinidas si no existen aún."""
    created = []
    for c in DEFAULT_CURRENCIES:
        exists = db.query(Currency).filter(Currency.code == c["code"]).first()
        if not exists:
            db.add(Currency(**c))
            created.append(c["code"])
    db.commit()
    return {"seeded": created}