from datetime import datetime
from typing import List, Optional

from sqlalchemy import String, Integer, Float, DateTime, ForeignKey, JSON  # <-- tambah JSON
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class Quotation(Base):
    __tablename__ = "quotations"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    quotation_number: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    supplier_name: Mapped[str] = mapped_column(String(200))
    confidence: Mapped[str] = mapped_column(String(10))  # HIGH / MEDIUM / LOW
    confidence_score: Mapped[float] = mapped_column(Float, default=0.0)  # <-- tambah (0-100)
    requires_review: Mapped[bool] = mapped_column(default=False)
    validation_errors: Mapped[Optional[str]] = mapped_column(String(500))
    confidence_details: Mapped[Optional[dict]] = mapped_column(JSON, nullable=True)  # <-- tambah (breakdown)
    created_at: Mapped[datetime] = mapped_column(DateTime, default=datetime.utcnow)

    items: Mapped[List["QuotationItem"]] = relationship(back_populates="quotation", cascade="all, delete-orphan")


class QuotationItem(Base):
    __tablename__ = "quotation_items"

    id: Mapped[int] = mapped_column(primary_key=True, index=True)
    quotation_id: Mapped[int] = mapped_column(ForeignKey("quotations.id"), index=True)
    part_id: Mapped[Optional[str]] = mapped_column(String(50))
    part_number: Mapped[str] = mapped_column(String(100))
    canonical_name: Mapped[Optional[str]] = mapped_column(String(200))
    description: Mapped[str] = mapped_column(String(500))
    quantity: Mapped[int] = mapped_column(Integer)
    unit_price: Mapped[float] = mapped_column(Float)
    currency: Mapped[str] = mapped_column(String(10))
    lead_time_days: Mapped[Optional[int]] = mapped_column(Integer)
    warranty_months: Mapped[Optional[int]] = mapped_column(Integer)
    condition: Mapped[Optional[str]] = mapped_column(String(50))

    quotation: Mapped["Quotation"] = relationship(back_populates="items")