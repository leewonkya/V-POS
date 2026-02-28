"""
Inventory domain models.

Inventory   — one row per product, tracks current stock level.
StockAdjustment — immutable audit log for every stock change.
                  Extends Base directly (no soft-delete, records are permanent).
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BaseModel


# PostgreSQL ENUM — migration handles DDL (create_type=False on model side)
adjustment_type_enum = SAEnum(
    "IN",           # Stock received (purchase order)
    "OUT",          # Stock removed (loss, damage, expiry)
    "ADJUSTMENT",   # Manual correction
    "SALE",         # Deducted by receipt (automated)
    "REFUND",       # Restored by refund (automated)
    "INITIAL",      # First-time stock setup
    name="adjustment_type_enum",
    create_constraint=True,
)


class Inventory(BaseModel):
    """
    Current stock level for a product (one-to-one with Product).

    Business rules (enforced at service layer):
      - quantity must never go below 0
      - auto-created with quantity=0 when a product is created
      - low_stock flag: quantity <= low_stock_threshold
      - last_adjusted_at updated on every stock change
    """

    __tablename__ = "inventory"

    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        unique=True,
        index=True,
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    low_stock_threshold: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    last_adjusted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    product: Mapped["Product"] = relationship("Product", back_populates="inventory")  # type: ignore[name-defined]
    adjustments: Mapped[list["StockAdjustment"]] = relationship(
        "StockAdjustment",
        back_populates="inventory",
        order_by="desc(StockAdjustment.created_at)",
    )

    @property
    def is_low_stock(self) -> bool:
        return self.quantity <= self.low_stock_threshold


class StockAdjustment(Base):
    """
    Immutable audit record for every stock movement.

    Extends Base directly — no soft-delete, records are permanent.
    SALE / REFUND rows are created automatically by the Receipt module.
    IN / OUT / ADJUSTMENT / INITIAL rows are created manually or on product creation.
    """

    __tablename__ = "stock_adjustments"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
        index=True,
    )
    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    inventory_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("inventory.id", ondelete="CASCADE"),
        nullable=False,
    )
    adjustment_type: Mapped[str] = mapped_column(adjustment_type_enum, nullable=False)
    quantity: Mapped[int] = mapped_column(
        Integer, nullable=False,
        comment="Delta: positive = add, negative = deduct",
    )
    quantity_before: Mapped[int] = mapped_column(Integer, nullable=False)
    quantity_after: Mapped[int] = mapped_column(Integer, nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    reference_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), nullable=True,
        comment="Links to receipt.id for SALE/REFUND rows",
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=False,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # Relationships
    inventory: Mapped["Inventory"] = relationship("Inventory", back_populates="adjustments")
    creator: Mapped["User"] = relationship("User")  # type: ignore[name-defined]
