from pydantic import BaseModel

class QuotationItem(BaseModel):
    description: str | None = None
    part_number: str | None = None
    quantity: int | None = None
    unit_price: float | None = None
    currency: str | None = "IDR" 
    lead_time_days: int | None = None
    warranty_months: int | None = None
    condition: str | None = None


class QuotationExtraction(BaseModel):
    quotation_number: str | None = None
    supplier_name: str | None = None
    items: list[QuotationItem] = []


class NormalizedQuotationItem(BaseModel):
    part_id: str| None = None
    part_number: str
    canonical_name: str | None = None
    description: str
    quantity: int
    unit_price: float
    currency:  str
    lead_time_days: int | None = None
    warranty_months: int | None = None
    condition: str | None = None

class NormalizedQuotation(BaseModel):
    quotation_number: str
    supplier_name: str
    items: list[NormalizedQuotationItem]