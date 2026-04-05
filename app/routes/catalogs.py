from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.models.document_type import DocumentType
from app.schemas.document_type import DocumentTypeResponse

router = APIRouter(prefix="/catalogs", tags=["Catalogs"])


@router.get("/document-types", response_model=list[DocumentTypeResponse])
def get_document_types(db: Session = Depends(get_db)):
    return (
        db.query(DocumentType)
        .filter(DocumentType.is_active == True)
        .order_by(DocumentType.id.asc())
        .all()
    )