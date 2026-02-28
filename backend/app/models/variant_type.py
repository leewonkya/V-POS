"""
VariantType and VariantTypeValue models.

VariantType      — a dimension used for product variants (e.g. SIZE, COLOR, GRADE).
VariantTypeValue — a predefined option for a select-style variant type.

These power the FE "Variant Builder" form by providing a dynamic schema:
  GET /products/{id}?include=variant_schema
  → returns active types + their allowed values

input_type values
-----------------
  select  — user picks from VariantTypeValue list (FE renders a <select>)
  text    — user types free text (FE renders an <input type="text">)
  number  — user types a number (FE renders an <input type="number">)
"""

import uuid
from typing import List, Optional

from sqlalchemy import Boolean, ForeignKey, Integer, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel


class VariantType(BaseModel):
    __tablename__ = "variant_types"

    # Unique uppercase code used as the key in ProductVariant.attributes JSONB
    # e.g. "SIZE", "COLOR", "GRADE", "WEIGHT"
    code: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    name: Mapped[str] = mapped_column(String(100), nullable=False)
    # Controls how the FE renders the input field
    input_type: Mapped[str] = mapped_column(
        String(20), nullable=False, default="text",
        comment="select | text | number",
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)

    # Predefined values (only relevant when input_type='select')
    values: Mapped[List["VariantTypeValue"]] = relationship(
        "VariantTypeValue",
        back_populates="variant_type",
        cascade="all, delete-orphan",
        order_by="VariantTypeValue.sort_order",
    )


class VariantTypeValue(BaseModel):
    __tablename__ = "variant_type_values"

    variant_type_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("variant_types.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    # Optional short machine code (e.g. "XL"), falls back to value if omitted
    code: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    # Human-readable label shown in FE (e.g. "Extra Large")
    label: Mapped[str] = mapped_column(String(100), nullable=False)
    # The actual stored value written into ProductVariant.attributes (e.g. "XL")
    value: Mapped[str] = mapped_column(String(100), nullable=False)
    sort_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    variant_type: Mapped["VariantType"] = relationship(
        "VariantType",
        back_populates="values",
    )
