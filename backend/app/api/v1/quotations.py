from fastapi import APIRouter, File, HTTPException, UploadFile, Depends
from sqlalchemy.orm import Session

from app.services.document_processor import process_document
from app.services.validation_services import validate_quotation
from app.services.quotation_normalizer import normalize_quotation
from app.services.confidence_service import calculate_confidence
from app.services.db_services import save_quotation
from app.db.database import get_db
from app.models import Quotation

router = APIRouter(prefix="/quotations", tags=["Quotations"])


@router.post("/upload")
async def upload_quotation(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not file.filename:
        raise HTTPException(status_code=400, detail="Filename is required")

    content = await file.read()

    try:
        extracted = process_document(file.filename, content)
        validation = validate_quotation(extracted)
        confidence = calculate_confidence(extracted)
        normalized = normalize_quotation(extracted)
        saved = save_quotation(db, normalized, validation, confidence)

        return {
            "id": saved.id,
            "quotation_number": saved.quotation_number,
            "supplier_name": saved.supplier_name,
            "confidence_level": saved.confidence,
            "requires_review": saved.requires_review,
            "validation_errors":saved.validation_errors,
            "confidence_details":saved.confidence_details,
            "create_at": saved.created_at.isoformat(),
            "items": [
                {
                    "part_id": item.part_id,
                    "part_number": item.part_number,
                    "canonical_name": item.canonical_name,
                    "description": item.description,
                    "quantity": item.quantity,
                    "unit_price": item.unit_price,
                    "currency": item.currency,
                    "lead_time_days": item.lead_time_days,
                    "warranty_months": item.warranty_months,
                    "condition": item.condition,
                }
                for item in saved.items
            ],
        }

    except ValueError as error:
        raise HTTPException(status_code=400, detail=str(error))


@router.get("/{quotation_id}")
def get_quotation(
    quotation_id: int,
    db: Session = Depends(get_db),
):
    quotation = db.query(Quotation).filter(Quotation.id == quotation_id).first()
    if not quotation:
        raise HTTPException(status_code=404, detail="Quotation not found")

    return {
        "id": quotation.id,
        "quotation_number": quotation.quotation_number,
        "supplier_name": quotation.supplier_name,
        "confidence_level": quotation.confidence,
        "confidence_score": quotation.confidence_score,
        "requires_review": quotation.requires_review,
        "validation_errors": quotation.validation_errors,
        "confidence_details": quotation.confidence_details,
        "created_at": quotation.created_at.isoformat(),
        "items": [
            {
                "part_id": item.part_id,
                "part_number": item.part_number,
                "canonical_name": item.canonical_name,
                "description": item.description,
                "quantity": item.quantity,
                "unit_price": item.unit_price,
                "currency": item.currency,
                "lead_time_days": item.lead_time_days,
                "warranty_months": item.warranty_months,
                "condition": item.condition,
            }
            for item in quotation.items
        ],
    }