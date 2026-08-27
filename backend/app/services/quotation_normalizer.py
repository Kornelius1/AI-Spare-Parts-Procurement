from app.schemas.quotation import (
    NormalizedQuotation,
    NormalizedQuotationItem,
    QuotationExtraction,
)

PART_CATALOG = {
    "CAT-HP-390-001":{
        "part_id": "PART-001",
        "canonical_name": "Main Hydraulic Pump"
    },
}


def normalize_quotation(
    quotation: QuotationExtraction,
) -> NormalizedQuotation:

    normalized_items = []

    for item in quotation.items:

        part = PART_CATALOG.get(item.part_number)

        normalized_items.append(
            NormalizedQuotationItem(
                part_id=part["part_id"] if part else None,
                part_number=item.part_number,
                canonical_name=(
                    part["canonical_name"] if part else None
                ),
                description=item.description,
                quantity=item.quantity,
                unit_price=item.unit_price,
                currency=item.currency.upper(),
                lead_time_days=item.lead_time_days,
                warranty_months=item.warranty_months,
                condition=(
                    item.condition.upper() 
                    if item.condition else None
                ),

            )
        )

    return NormalizedQuotation(
        quotation_number=quotation.quotation_number,
        supplier_name=quotation.supplier_name,
        items=normalized_items,
    )