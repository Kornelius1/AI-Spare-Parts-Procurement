from pydantic import BaseModel
from typing import Optional


class ConfidenceBreakdown(BaseModel):
    quotation_number: bool
    supplier_name: bool
    items_count: int
    part_number: bool
    description: bool
    quantity: bool
    unit_price: bool
    currency: bool
    lead_time_days: bool
    warranty_months: bool
    condition: bool


class ConfidenceResult(BaseModel):
    score: float  # 0-100
    requires_review: bool
    breakdown: ConfidenceBreakdown
    confidence_level: str  # HIGH, MEDIUM, LOW
    missing_fields: list[str]
    warnings: list[str]