from typing import List, Optional
from pydantic import BaseModel


class ValidationResult(BaseModel):
    confidence: str  
    requires_review: bool
    validation_errors: List[str]