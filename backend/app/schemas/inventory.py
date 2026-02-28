"""
Inventory Pydantic schemas.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator

from app.models.inventory import MANUAL_TYPES


# ── Request schemas ────────────────────────────────────────────────────────────

class StockAdjustRequest(BaseModel):
    """
    Manual stock adjustment payload.

    Direction rules:
      PURCHASE, INITIAL          → always INBOUND  (quantity must be > 0)
      DISPOSAL, SUPPLIER_RETURN  → always OUTBOUND (quantity must be > 0)
      ADJUSTMENT                 → signed quantity (positive = add, negative = deduct, nonzero)
    """

    product_id: UUID
    adjustment_type: str = Field(
        ...,
        description=(
            "PURCHASE | INITIAL | DISPOSAL | SUPPLIER_RETURN | ADJUSTMENT\n"
            "SALE and SALE_REFUND are automated by the Receipt module."
        ),
    )
    quantity: int = Field(
        ...,
        description=(
            "Absolute quantity for directional types (PURCHASE/INITIAL/DISPOSAL/SUPPLIER_RETURN).\n"
            "Signed integer for ADJUSTMENT (positive = add, negative = deduct)."
        ),
    )
    reason: Optional[str] = Field(default=None, max_length=500)

    @field_validator("adjustment_type")
    @classmethod
    def validate_type(cls, v: str) -> str:
        upper = v.upper()
        if upper not in MANUAL_TYPES:
            raise ValueError(
                f"adjustment_type must be one of: {', '.join(sorted(MANUAL_TYPES))}. "
                "SALE and SALE_REFUND are automated by the Receipt module."
            )
        return upper

    @model_validator(mode="after")
    def validate_quantity(self) -> "StockAdjustRequest":
        qty = self.quantity
        adj_type = self.adjustment_type
        if adj_type == "ADJUSTMENT":
            if qty == 0:
                raise ValueError("ADJUSTMENT quantity must be nonzero")
        else:
            # All other manual types are directional — quantity must be positive
            if qty <= 0:
                raise ValueError(
                    f"{adj_type}: quantity must be a positive integer "
                    "(the direction is determined by the type)"
                )
        return self


class StockTakeItem(BaseModel):
    """Single item in a bulk stock-take (set absolute quantity)."""

    product_id: UUID
    quantity: int = Field(..., ge=0)
    reason: Optional[str] = Field(default=None, max_length=500)


class StockTakeRequest(BaseModel):
    """
    Bulk stock-take: set absolute quantities for multiple products at once.
    Creates an ADJUSTMENT audit record for each item whose quantity changed.
    """

    items: list[StockTakeItem] = Field(..., min_length=1)
    reason: Optional[str] = Field(
        default="Periodic stock count",
        max_length=500,
    )


class ThresholdUpdateRequest(BaseModel):
    """Update low-stock alert threshold for a single inventory row."""

    low_stock_threshold: int = Field(..., ge=0)


# ── Response schemas ───────────────────────────────────────────────────────────

class StockAdjustmentOut(BaseModel):
    """Single adjustment record (audit log entry)."""

    id: UUID
    product_id: UUID
    adjustment_type: str
    quantity: int           # signed delta: positive = added, negative = deducted
    quantity_before: int
    quantity_after: int
    reason: Optional[str]
    reference_type: Optional[str]   # RECEIPT | PURCHASE_ORDER | None
    reference_id: Optional[UUID]
    created_by: UUID
    created_at: datetime

    model_config = {"from_attributes": True}


class InventoryOut(BaseModel):
    """Full inventory row for a single product."""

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
    """Compact row used in the paginated inventory list."""

    product_id: UUID
    product_name: str
    product_sku: str
    quantity: int
    low_stock_threshold: int
    is_low_stock: bool

    model_config = {"from_attributes": True}
