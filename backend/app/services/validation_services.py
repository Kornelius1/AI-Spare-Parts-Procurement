from app.schemas.quotation import QuotationExtraction
from app.schemas.validation import ValidationResult


def validate_quotation(quotation: QuotationExtraction) -> ValidationResult:
    errors = []
    requires_review = False

    # 1. Cek field wajib
    required_fields = {
        "quotation_number": quotation.quotation_number,
        "supplier_name": quotation.supplier_name,
        "items": quotation.items,
    }

    if not required_fields["quotation_number"]:
        errors.append("quotation_number is missing")
        requires_review = True
    if not required_fields["supplier_name"]:
        errors.append("supplier_name is missing")
        requires_review = True
    if not required_fields["items"]:
        errors.append("no items found")
        requires_review = True

    # 2. Cek setiap item
    all_fields_present = True
    for idx, item in enumerate(quotation.items):
        if not item.part_number:
            errors.append(f"item[{idx}].part_number is missing")
            requires_review = True
            all_fields_present = False
        if item.quantity is None or item.quantity <= 0:
            errors.append(f"item[{idx}].quantity must be > 0 (got {item.quantity})")
            requires_review = True
            all_fields_present = False
        if item.unit_price is None or item.unit_price <= 0:
            errors.append(f"item[{idx}].unit_price must be > 0 (got {item.unit_price})")
            requires_review = True
            all_fields_present = False
        if not item.currency:
            errors.append(f"item[{idx}].currency is missing")
            requires_review = True
            all_fields_present = False

    # 3. Tentukan confidence
    if all_fields_present and quotation.quotation_number and quotation.supplier_name and quotation.items:
        confidence = "HIGH"
    else:
        confidence = "LOW"

    # 4. Tambahan: part tidak ditemukan di catalog (bisa ditambahkan di normalization)
    # Tapi untuk sekarang, kita hanya validasi extraction.

    return ValidationResult(
        confidence=confidence,
        requires_review=requires_review,
        validation_errors=errors,
    )