"""
ProductVariant model.

One row per variant of a product (e.g. T-Shirt / S / Red).
Inherits id, created_at, updated_at, is_deleted, deleted_at from BaseModel.

If cost_price / selling_price / unit are NULL they inherit from the parent Product.
SKU is auto-generated as {parent_sku}-{XXXX} when not provided explicitly.
"""

import uuid
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import Boolean, ForeignKey, Numeric, String
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel


class ProductVariant(BaseModel):
    __tablename__ = "product_variants"

    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    sku: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    barcode: Mapped[Optional[str]] = mapped_column(
        String(100), unique=True, nullable=True, index=True
    )
    # e.g. {"size": "S", "color": "Red"}
    attributes: Mapped[Optional[dict]] = mapped_column(JSONB, nullable=True)

    # NULL = inherit from parent Product
    cost_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)
    selling_price: Mapped[Optional[Decimal]] = mapped_column(Numeric(12, 2), nullable=True)
    unit: Mapped[Optional[str]] = mapped_column(String(20), nullable=True)

    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # ── Relationships ──────────────────────────────────────────────────────────
    product: Mapped["Product"] = relationship(  # type: ignore[name-defined]
        "Product",
        back_populates="variants",
    )
    inventories: Mapped[List["Inventory"]] = relationship(  # type: ignore[name-defined]
        "Inventory",
        back_populates="variant",
        foreign_keys="[Inventory.variant_id]",
    )
