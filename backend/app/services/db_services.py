from sqlalchemy.orm import Session
from app.models import Quotation, QuotationItem
from app.schemas.confidence import ConfidenceResult
from app.schemas.quotation import NormalizedQuotation
from app.schemas.validation import ValidationResult


def save_quotation(
    db: Session,
    normalized: NormalizedQuotation,
    validation: ValidationResult,
    confidence: ConfidenceResult,
) -> Quotation:
    # Buat instance Quotation
    db_quotation = Quotation(
        quotation_number=normalized.quotation_number,
        supplier_name=normalized.supplier_name,
        confidence=confidence.confidence_level,
        confidence_score=confidence.score,
        requires_review=validation.requires_review,
        validation_errors="; ".join(validation.validation_errors) if validation.validation_errors else None,
        confidence_details=confidence.model_dump(),
    )
    db.add(db_quotation)
    db.flush()  # untuk mendapatkan id

    # Buat items
    for item in normalized.items:
        db_item = QuotationItem(
            quotation_id=db_quotation.id,
            part_id=item.part_id,
            part_number=item.part_number,
            canonical_name=item.canonical_name,
            description=item.description,
            quantity=item.quantity,
            unit_price=item.unit_price,
            currency=item.currency,
            lead_time_days=item.lead_time_days,
            warranty_months=item.warranty_months,
            condition=item.condition,
        )
        db.add(db_item)

    db.commit()
    db.refresh(db_quotation)
    return db_quotation