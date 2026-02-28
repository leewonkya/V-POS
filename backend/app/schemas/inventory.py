"""
Inventory Pydantic schemas.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator


VALID_ADJUSTMENT_TYPES = {"IN", "OUT", "ADJUSTMENT", "INITIAL"}
# SALE and REFUND are reserved for the Receipt module (automated)


# ── Request schemas ────────────────────────────────────────────────────────────

class StockAdjustRequest(BaseModel):
    """Manual stock adjustment payload."""

    product_id: UUID
    adjustment_type: str = Field(
        ..., description="IN | OUT | ADJUSTMENT | INITIAL"
    )
    quantity: int = Field(..., description="Absolute quantity (always positive)")
    reason: Optional[str] = Field(default=None, max_length=500)

    @field_validator("adjustment_type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        upper = v.upper()
        if upper not in VALID_ADJUSTMENT_TYPES:
            raise ValueError(
                f"adjustment_type must be one of: {', '.join(sorted(VALID_ADJUSTMENT_TYPES))}"
            )
        return upper

    @field_validator("quantity")
    @classmethod
    def validate_qty(cls, v: int) -> int:
        if v <= 0:
            raise ValueError("quantity must be a positive integer")
        return v


class StockTakeItem(BaseModel):
    """Single item in a bulk stock-take (set absolute quantity)."""

    product_id: UUID
    quantity: int = Field(..., ge=0)
    reason: Optional[str] = Field(default=None, max_length=500)


class StockTakeRequest(BaseModel):
    """Bulk stock-take: set absolute quantities for multiple products at once."""

    items: list[StockTakeItem] = Field(..., min_length=1)
    reason: Optional[str] = Field(
        default="Periodic stock count",
        max_length=500,
    )


class ThresholdUpdateRequest(BaseModel):
    """Update low-stock threshold for a single inventory row."""

    low_stock_threshold: int = Field(..., ge=0)


# ── Response schemas ───────────────────────────────────────────────────────────

class StockAdjustmentOut(BaseModel):
    """Single adjustment record (audit log entry)."""

    id: UUID
    product_id: UUID
    adjustment_type: str
    quantity: int
    quantity_before: int
    quantity_after: int
    reason: Optional[str]
    reference_id: Optional[UUID]
    created_by: UUID
    created_at: datetime

    model_config = {"from_attributes": True}


class InventoryOut(BaseModel):
    """Single inventory row."""

    id: UUID
    product_id: UUID
    product_name: str
    product_sku: str
    quantity: int
    low_stock_threshold: int
    is_low_stock: bool
    last_adjusted_at: Optional[datetime]
    updated_at: datetime

    model_config = {"from_attributes": True}


class InventoryListOut(BaseModel):
    """Compact row for the inventory list."""

    product_id: UUID
    product_name: str
    product_sku: str
    quantity: int
    low_stock_threshold: int
    is_low_stock: bool

    model_config = {"from_attributes": True}
