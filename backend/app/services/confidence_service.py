from typing import List, Optional

from app.schemas.quotation import QuotationExtraction, QuotationItem
from app.schemas.confidence import ConfidenceResult, ConfidenceBreakdown


def calculate_confidence(extracted: QuotationExtraction) -> ConfidenceResult:
    """
    Calculate confidence score for extracted quotation.
    
    Score breakdown (max 100):
    - Quotation-level fields (2 fields): 20 points (10 each)
    - Item-level fields (8 fields per item): 80 points (10 each)
    - If multiple items, fields from first item are used.
    """
    if not extracted or not extracted.items:
        return ConfidenceResult(
            score=0.0,
            requires_review=True,
            breakdown=ConfidenceBreakdown(
                quotation_number=False,
                supplier_name=False,
                items_count=0,
                part_number=False,
                description=False,
                quantity=False,
                unit_price=False,
                currency=False,
                lead_time_days=False,
                warranty_months=False,
                condition=False,
            ),
            confidence_level="LOW",
            missing_fields=["quotation_number", "supplier_name", "items"],
            warnings=["No items extracted"],
        )

    item = extracted.items[0]

    # Determine which fields are present
    fields = {
        "quotation_number": bool(extracted.quotation_number),
        "supplier_name": bool(extracted.supplier_name),
        "part_number": bool(item.part_number),
        "description": bool(item.description),
        "quantity": bool(item.quantity),
        "unit_price": bool(item.unit_price),
        "currency": bool(item.currency),
        "lead_time_days": bool(item.lead_time_days),
        "warranty_months": bool(item.warranty_months),
        "condition": bool(item.condition),
    }

    present_count = sum(fields.values())
    total_fields = len(fields)
    score = round((present_count / total_fields) * 100, 2)

    # Build breakdown
    breakdown = ConfidenceBreakdown(
        quotation_number=fields["quotation_number"],
        supplier_name=fields["supplier_name"],
        items_count=len(extracted.items),
        part_number=fields["part_number"],
        description=fields["description"],
        quantity=fields["quantity"],
        unit_price=fields["unit_price"],
        currency=fields["currency"],
        lead_time_days=fields["lead_time_days"],
        warranty_months=fields["warranty_months"],
        condition=fields["condition"],
    )

    # Determine confidence level
    if score >= 80:
        level = "HIGH"
    elif score >= 50:
        level = "MEDIUM"
    else:
        level = "LOW"

    # Missing fields
    missing = [field for field, present in fields.items() if not present]

    # Warnings
    warnings = []
    if not extracted.quotation_number:
        warnings.append("Quotation number missing")
    if not extracted.supplier_name:
        warnings.append("Supplier name missing")
    if len(extracted.items) == 0:
        warnings.append("No items extracted")
    if item.quantity is not None and item.quantity <= 0:
        warnings.append("Quantity is zero or negative")
    if item.unit_price is not None and item.unit_price <= 0:
        warnings.append("Unit price is zero or negative")
    if item.lead_time_days is not None and item.lead_time_days < 0:
        warnings.append("Lead time is negative")
    if item.warranty_months is not None and item.warranty_months < 0:
        warnings.append("Warranty is negative")

    # Requires review if score < 80 or any warning
    requires_review = (score < 80) or bool(warnings)

    return ConfidenceResult(
        score=score,
        requires_review=requires_review,
        breakdown=breakdown,
        confidence_level=level,
        missing_fields=missing,
        warnings=warnings,
    )