from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.deps import get_current_user
from app.db.database import get_db
from app.models.debt_concept import DebtConcept
from app.models.user import User
from app.schemas.debt_concept import DebtConceptCreate, DebtConceptResponse

router = APIRouter(prefix="/debt-concepts", tags=["Debt Concepts"])


@router.post("/", response_model=DebtConceptResponse, status_code=status.HTTP_201_CREATED)
def create_debt_concept(
    data: DebtConceptCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    name = data.name.strip()

    if not name:
        raise HTTPException(status_code=400, detail="El nombre del concepto es obligatorio")

    existing = (
        db.query(DebtConcept)
        .filter(
            DebtConcept.company_id == current_user.company_id,
            DebtConcept.name == name,
        )
        .first()
    )

    if existing:
        raise HTTPException(status_code=400, detail="Ese concepto ya existe")

    concept = DebtConcept(
        company_id=current_user.company_id,
        name=name,
        description=data.description,
    )

    db.add(concept)
    db.commit()
    db.refresh(concept)
    return concept


@router.get("/", response_model=list[DebtConceptResponse])
def list_debt_concepts(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    items = (
        db.query(DebtConcept)
        .filter(DebtConcept.company_id == current_user.company_id)
        .order_by(DebtConcept.name.asc())
        .all()
    )
    return items