from io import BytesIO
import re

from openpyxl import load_workbook
from pypdf import PdfReader

from app.schemas.quotation import QuotationExtraction, QuotationItem
from app.services.quotation_normalizer import normalize_quotation
from app.services.validation_services import validate_quotation
from app.services.llm_extraction import extract_with_llm
from app.services.ocr_extraction import is_pdf_scanned, ocr_pdf
from app.services.confidence_service import calculate_confidence


# ---------------------------------------------------------------------------
# Regex patterns
# ---------------------------------------------------------------------------

SUPPLIER_PATTERN = re.compile(
    r"^\s*(PT\s+[A-Za-z\s&]+?)(?=\s*(?:QUOTATION|Quote No:|Item Description:)|$)",
    re.MULTILINE | re.IGNORECASE,
)

SUPPLIER_FALLBACK_PATTERN = re.compile(
    r"^\s*PT\s+[A-Za-z\s&]+",
    re.IGNORECASE,
)

SUPPLIER_CUTOFF_PATTERN = re.compile(
    r"(?:QUOTATION|Quote No:|Item Description:)",
    re.IGNORECASE,
)

QUOTATION_NUMBER_PATTERN = re.compile(
    r"(?:No|Quote No):\s*([\w-]+)",
    re.IGNORECASE,
)

DESCRIPTION_PATTERNS = (
    re.compile(
        r"Item Description\s*[:.]?\s*(.+?)(?=\s*Part No:|$)",
        re.IGNORECASE,
    ),
    re.compile(
        r"Description\s*[:.]?\s*(.+?)(?=\s*Part No:|$)",
        re.IGNORECASE,
    ),
)

PART_NUMBER_PATTERN = re.compile(
    r"Part\s*No\s*[:.]?\s*([\w-]+)",
    re.IGNORECASE,
)

QUANTITY_PATTERN = re.compile(
    r"Qty\s*[:.]?\s*(\d+)",
    re.IGNORECASE,
)

PRICE_PATTERN = re.compile(
    r"(?:Unit Price|PRICE/UNIT)\s*[:.]?\s*(IDR|Rp|USD|\$)\s*([\d,.]+)",
    re.IGNORECASE,
)

CURRENCY_PATTERN = re.compile(
    r"(Rp|USD|\$)\s*([\d,.]+)",
    re.IGNORECASE,
)

DELIVERY_PATTERN = re.compile(
    r"(?:Delivery|Estimated Delivery)\s*:\s*(\d+)",
    re.IGNORECASE,
)

WARRANTY_PATTERN = re.compile(
    r"Warranty\s*[:.]?\s*(\d+)",
    re.IGNORECASE,
)

WARRANTY_NA_PATTERN = re.compile(
    r"Warranty\s*[:.]?\s*N/A",
    re.IGNORECASE,
)

CONDITION_PATTERN = re.compile(
    r"(?:Condition|Product Type|Status|Goods Condition)\s*[:.]?\s*(\S+)",
    re.IGNORECASE,
)

TABLE_PATTERNS = (
    re.compile(
        r"DESCRIPTION\s+CODE\s+QTY\s*\n?\s*(.+?)\s{2,}(\S+)\s{2,}(\d+)",
        re.IGNORECASE | re.DOTALL,
    ),
    re.compile(
        r"DESCRIPTION\s+CODE\s+QTY\s*\n?\s*(.+?)\s+(\S+)\s+(\d+)",
        re.IGNORECASE | re.DOTALL,
    ),
    re.compile(
        r"DESCRIPTION\s+CODE\s+QTY\s*\n?\s*(.+?)\t+(\S+)\t+(\d+)",
        re.IGNORECASE | re.DOTALL,
    ),
)

PRICE_VALUE_PATTERN = re.compile(r"([\d,.]+)")
DAYS_PATTERN = re.compile(r"(\d+)\s*days?", re.IGNORECASE)
MONTHS_PATTERN = re.compile(r"(\d+)\s*months?", re.IGNORECASE)


# ---------------------------------------------------------------------------
# Generic helpers
# ---------------------------------------------------------------------------

def clean_text(value: str | None) -> str | None:
    if value is None:
        return None

    value = re.sub(r"[\n\r\t\x0b\x0c\x00]", " ", value)
    value = re.sub(r"[^\w\s\-&.,/()]", " ", value)
    value = " ".join(value.split())

    return value.strip() or None


def parse_currency(value: str | None) -> str:
    if not value:
        return "IDR"

    value = value.upper()

    if value in {"USD", "$"}:
        return "USD"

    return "IDR"


def parse_price(value: str | None) -> float | None:
    if not value:
        return None

    try:
        return float(value.replace(",", "").replace(".", ""))
    except ValueError:
        return None


def match_value(match: re.Match | None) -> str | None:
    return match.group(1) if match else None


# ---------------------------------------------------------------------------
# PDF / XLSX extraction
# ---------------------------------------------------------------------------

def extract_pdf(content: bytes) -> str:
    reader = PdfReader(BytesIO(content))

    return "\n".join(
        page.extract_text() or ""
        for page in reader.pages
    )


def extract_xlsx(content: bytes) -> list[list[object]]:
    workbook = load_workbook(
        BytesIO(content),
        data_only=True,
        read_only=True,
    )

    try:
        worksheet = workbook.active

        return [
            list(row)
            for row in worksheet.iter_rows(values_only=True)
        ]
    finally:
        workbook.close()


# ---------------------------------------------------------------------------
# Supplier
# ---------------------------------------------------------------------------

def extract_supplier_name(text: str) -> str | None:
    match = SUPPLIER_PATTERN.search(text)

    if match:
        raw = match.group(1)
        raw = SUPPLIER_CUTOFF_PATTERN.split(raw, maxsplit=1)[0]
        return clean_text(raw)

    for line in text.splitlines():
        match = SUPPLIER_FALLBACK_PATTERN.match(line)

        if not match:
            continue

        raw = SUPPLIER_CUTOFF_PATTERN.split(
            line.strip(),
            maxsplit=1,
        )[0]

        return clean_text(raw)

    return None


# ---------------------------------------------------------------------------
# Quotation extraction
# ---------------------------------------------------------------------------

def extract_quotation_from_text(text: str) -> QuotationExtraction:
    """
    Extract quotation data from raw PDF/OCR text.

    Extraction strategy:
    1. Label-based regex
    2. Table fallback
    3. Positional fallback
    """

    supplier_name = extract_supplier_name(text)

    quotation_match = QUOTATION_NUMBER_PATTERN.search(text)

    description = None
    for pattern in DESCRIPTION_PATTERNS:
        match = pattern.search(text)

        if match:
            description = match.group(1)
            break

    part_number_match = PART_NUMBER_PATTERN.search(text)
    quantity_match = QUANTITY_PATTERN.search(text)

    # -----------------------------------------------------------------------
    # Price
    # -----------------------------------------------------------------------

    price_match = PRICE_PATTERN.search(text)

    if price_match:
        currency = parse_currency(price_match.group(1))
        unit_price = parse_price(price_match.group(2))
    else:
        currency_match = CURRENCY_PATTERN.search(text)

        if currency_match:
            currency = parse_currency(currency_match.group(1))
            unit_price = parse_price(currency_match.group(2))
        else:
            currency = "IDR"
            unit_price = None

    # -----------------------------------------------------------------------
    # Table fallback
    # -----------------------------------------------------------------------

    if not description:
        table_match = None

        for pattern in TABLE_PATTERNS:
            table_match = pattern.search(text)

            if table_match:
                break

        if table_match:
            description = table_match.group(1).strip()

            if not part_number_match:
                part_number = table_match.group(2).strip()
            else:
                part_number = match_value(part_number_match)

            if not quantity_match:
                quantity = table_match.group(3).strip()
            else:
                quantity = match_value(quantity_match)

            if not part_number_match:
                part_number_match = None

            description = clean_text(description)

            if quantity:
                quantity_match = None
        else:
            part_number = match_value(part_number_match)
            quantity = match_value(quantity_match)
    else:
        part_number = match_value(part_number_match)
        quantity = match_value(quantity_match)

    # -----------------------------------------------------------------------
    # Standard fallback
    # -----------------------------------------------------------------------

    if not part_number:
        part_number = match_value(PART_NUMBER_PATTERN.search(text))

    if not quantity:
        quantity = match_value(QUANTITY_PATTERN.search(text))

    delivery_match = DELIVERY_PATTERN.search(text)

    # -----------------------------------------------------------------------
    # Warranty
    # -----------------------------------------------------------------------

    warranty_match = WARRANTY_PATTERN.search(text)

    if warranty_match:
        warranty_months = int(warranty_match.group(1))

        if warranty_months == 0:
            warranty_months = None
    else:
        warranty_months = None

    if warranty_months is None and WARRANTY_NA_PATTERN.search(text):
        warranty_months = None

    # -----------------------------------------------------------------------
    # Condition
    # -----------------------------------------------------------------------

    condition_match = CONDITION_PATTERN.search(text)

    condition = clean_text(
        match_value(condition_match)
    )

    if condition and condition.upper() in {
        "N/A",
        "NA",
        "NOT APPLICABLE",
    }:
        condition = None

    # -----------------------------------------------------------------------
    # Positional fallback
    # -----------------------------------------------------------------------

    if not description and not part_number and not quantity:
        (
            description,
            part_number,
            quantity,
            unit_price,
            currency,
            delivery_match,
            warranty_months,
            condition,
        ) = _extract_positional_fallback(
            text,
            unit_price=unit_price,
            currency=currency,
            delivery_match=delivery_match,
            warranty_months=warranty_months,
            condition=condition,
        )

    return QuotationExtraction(
        quotation_number=clean_text(
            match_value(quotation_match)
        ),
        supplier_name=supplier_name,
        items=[
            QuotationItem(
                description=clean_text(description),
                part_number=clean_text(part_number),
                quantity=_to_int(quantity),
                unit_price=unit_price,
                currency=currency,
                lead_time_days=(
                    int(delivery_match.group(1))
                    if delivery_match
                    else None
                ),
                warranty_months=warranty_months,
                condition=condition,
            )
        ],
    )


def _extract_positional_fallback(
    text: str,
    *,
    unit_price: float | None,
    currency: str,
    delivery_match: re.Match | None,
    warranty_months: int | None,
    condition: str | None,
) -> tuple[
    str | None,
    str | None,
    str | None,
    float | None,
    str,
    re.Match | None,
    int | None,
    str | None,
]:
    lines = [
        line.strip()
        for line in text.splitlines()
        if line.strip()
    ]

    quote_index = next(
        (
            index
            for index, line in enumerate(lines)
            if re.search(r"Quote No:", line, re.IGNORECASE)
        ),
        None,
    )

    if quote_index is None:
        return (
            None,
            None,
            None,
            unit_price,
            currency,
            delivery_match,
            warranty_months,
            condition,
        )

    values = lines[quote_index + 1:quote_index + 8]

    if len(values) < 7:
        return (
            None,
            None,
            None,
            unit_price,
            currency,
            delivery_match,
            warranty_months,
            condition,
        )

    description = values[0]
    part_number = values[1]
    quantity = values[2]
    price = values[3]
    lead_time = values[4]
    warranty = values[5]
    condition = values[6]

    # Price fallback
    if unit_price is None:
        price_match = CURRENCY_PATTERN.search(price)

        if price_match:
            currency = parse_currency(price_match.group(1))
            unit_price = parse_price(price_match.group(2))
        else:
            price_match = PRICE_VALUE_PATTERN.search(price)

            if price_match:
                currency = "IDR"
                unit_price = parse_price(price_match.group(1))

    # Delivery fallback
    delivery_match = DAYS_PATTERN.search(lead_time)

    # Warranty fallback
    warranty_match = MONTHS_PATTERN.search(warranty)

    if warranty_match:
        warranty_months = int(warranty_match.group(1)) or None

    condition = clean_text(condition)

    if condition and condition.upper() in {
        "N/A",
        "NA",
        "NOT APPLICABLE",
    }:
        condition = None

    return (
        description,
        part_number,
        quantity,
        unit_price,
        currency,
        delivery_match,
        warranty_months,
        condition,
    )


def _to_int(value: str | None) -> int | None:
    if not value:
        return None

    try:
        return int(value)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# PDF / XLSX public functions
# ---------------------------------------------------------------------------

def extract_quotation_from_pdf(content: bytes) -> QuotationExtraction:
    text = extract_pdf(content)
    return extract_quotation_from_text(text)


def extract_quotation_from_xlsx(content: bytes) -> QuotationExtraction:
    rows = extract_xlsx(content)

    if len(rows) < 6:
        raise ValueError("XLSX does not contain enough rows")

    supplier_name = rows[0][0] if rows[0] else None
    quotation_number = rows[2][1] if len(rows[2]) > 1 else None

    headers = rows[4]
    values = rows[5]

    data = dict(zip(headers, values))

    delivery_match = re.search(
        r"\d+",
        str(data.get("DELIVERY", "")),
    )

    warranty_match = re.search(
        r"\d+",
        str(data.get("WARRANTY", "")),
    )

    return QuotationExtraction(
        quotation_number=(
            str(quotation_number)
            if quotation_number is not None
            else None
        ),
        supplier_name=(
            str(supplier_name)
            if supplier_name is not None
            else None
        ),
        items=[
            QuotationItem(
                description=_clean_xlsx_value(
                    data.get("DESCRIPTION")
                ),
                part_number=_clean_xlsx_value(
                    data.get("CODE")
                ),
                quantity=_to_int(
                    data.get("QTY")
                ),
                unit_price=_to_float(
                    data.get("UNIT PRICE")
                ),
                currency=_clean_xlsx_value(
                    data.get("CURRENCY")
                ) or "IDR",
                lead_time_days=(
                    int(delivery_match.group())
                    if delivery_match
                    else None
                ),
                warranty_months=(
                    int(warranty_match.group())
                    if warranty_match
                    else None
                ),
                condition=_clean_xlsx_value(
                    data.get("CONDITION")
                ),
            )
        ],
    )


def _clean_xlsx_value(value: object) -> str | None:
    if value is None:
        return None

    return clean_text(str(value))


def _to_float(value: object) -> float | None:
    if value is None:
        return None

    try:
        return float(value)
    except (TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# Main document processing pipeline
# ---------------------------------------------------------------------------

def process_document(
    filename: str,
    content: bytes,
) -> QuotationExtraction:
    filename_lower = filename.lower()

    if filename_lower.endswith(".xlsx"):
        return extract_quotation_from_xlsx(content)

    if not filename_lower.endswith(".pdf"):
        raise ValueError(
            f"Unsupported document format: {filename_lower}"
        )

    # -----------------------------------------------------------------------
    # 1. Extract native PDF text once
    # -----------------------------------------------------------------------

    try:
        text = extract_pdf(content)
    except Exception as exc:
        print(f"PDF text extraction failed for {filename}: {exc}")
        text = ""

    extracted = (
        extract_quotation_from_text(text)
        if text.strip()
        else None
    )

    # -----------------------------------------------------------------------
    # 2. If native extraction failed, try OCR for scanned PDF
    # -----------------------------------------------------------------------

    if not extracted or not extracted.items:
        if is_pdf_scanned(content):
            print(f"Scanned PDF detected: {filename}")

            ocr_text = ocr_pdf(content)

            if ocr_text and len(ocr_text.strip()) > 50:
                print("OCR succeeded, extracting from OCR text...")

                text = ocr_text
                extracted = extract_quotation_from_text(text)

                if extracted and extracted.items:
                    print("OCR extraction succeeded")
                else:
                    print("OCR regex failed, trying LLM...")

                    llm_result = extract_with_llm(text)

                    if llm_result and llm_result.items:
                        return llm_result
            else:
                print("OCR failed or returned little text")

        # -------------------------------------------------------------------
        # 3. LLM fallback
        # -------------------------------------------------------------------

        if text.strip():
            print(f"Regex returned no data for {filename}, trying LLM...")

            llm_result = extract_with_llm(text)

            if llm_result and llm_result.items:
                print(f"LLM succeeded for {filename}")
                return llm_result

        print(f"Extraction failed for {filename}")

        return QuotationExtraction(
            quotation_number=None,
            supplier_name=None,
            items=[],
        )

    # -----------------------------------------------------------------------
    # 4. Validate regex result
    # -----------------------------------------------------------------------

    validation = validate_quotation(extracted)
    confidence = calculate_confidence(extracted)

    if validation.confidence == "LOW" or confidence.score < 70:
        print(
            f"Confidence LOW for {filename}, "
            "trying LLM..."
        )

        # IMPORTANT:
        # Use the already extracted text.
        # Do NOT call extract_pdf(content) again.
        llm_result = extract_with_llm(text)

        if llm_result and llm_result.items:
            print(f"LLM extraction succeeded for {filename}")
            return llm_result

        print(
            "LLM returned empty or None, "
            "using regex result"
        )

    return extracted