"""
Inventory domain models.

Inventory       — one row per product, tracks current stock level.
StockAdjustment — immutable audit log for every stock change.
                  Extends Base directly (no soft-delete, records are permanent).

Stock flow directions
---------------------
INBOUND  (quantity increases):
  PURCHASE        — goods received from supplier (links to future PurchaseOrder)
  INITIAL         — opening stock setup at system go-live
  SALE_REFUND     — customer returns goods (links to Receipt, automated by ReceiptService)
  ADJUSTMENT(+)   — manual positive correction

OUTBOUND (quantity decreases):
  SALE            — POS sale to customer (links to Receipt, automated by ReceiptService)
  DISPOSAL        — loss, damage, expiry written off manually
  SUPPLIER_RETURN — goods returned back to supplier
  ADJUSTMENT(-)   — manual negative correction
"""

import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, Integer, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BaseModel


# PostgreSQL ENUM — migration handles DDL creation (create_type handled in migration)
adjustment_type_enum = SAEnum(
    "PURCHASE",         # Inbound: goods received from supplier
    "INITIAL",          # Inbound: opening stock on go-live
    "SALE_REFUND",      # Inbound: customer return (automated by ReceiptService)
    "ADJUSTMENT",       # Manual correction — quantity stored as signed int (+ or -)
    "SALE",             # Outbound: POS sale (automated by ReceiptService)
    "DISPOSAL",         # Outbound: loss, damage, or expiry written off
    "SUPPLIER_RETURN",  # Outbound: returning goods to supplier
    name="adjustment_type_enum",
    create_constraint=True,
)

# Types that increase stock (service uses +delta)
INBOUND_TYPES: frozenset[str] = frozenset({"PURCHASE", "INITIAL", "SALE_REFUND"})

# Types that decrease stock (service uses -delta)
OUTBOUND_TYPES: frozenset[str] = frozenset({"SALE", "DISPOSAL", "SUPPLIER_RETURN"})

# Types that users can submit manually via the API (SALE / SALE_REFUND are automated)
MANUAL_TYPES: frozenset[str] = frozenset(
    {"PURCHASE", "INITIAL", "DISPOSAL", "SUPPLIER_RETURN", "ADJUSTMENT"}
)

# Reference source types (stored in StockAdjustment.reference_type)
REF_RECEIPT = "RECEIPT"           # reference_id → receipts.id
REF_PURCHASE_ORDER = "PURCHASE_ORDER"  # reference_id → future purchase_orders.id


class Inventory(BaseModel):
    """
    Current stock level for a product or product variant.

    One row per (product_id, variant_id) pair:
      - variant_id IS NULL  → base product stock
      - variant_id IS NOT NULL → variant-specific stock

    Uniqueness is enforced by two partial indexes (see migration 007):
      UNIQUE (product_id) WHERE variant_id IS NULL
      UNIQUE (variant_id) WHERE variant_id IS NOT NULL

    Business rules (enforced at service layer):
      - quantity must never go below 0
      - auto-created with quantity=0 when a product/variant is created
      - is_low_stock flag: quantity <= low_stock_threshold
      - last_adjusted_at updated on every stock change
    """

    __tablename__ = "inventory"

    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    variant_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("product_variants.id", ondelete="CASCADE"),
        nullable=True,
        index=True,
    )
    quantity: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    low_stock_threshold: Mapped[int] = mapped_column(Integer, nullable=False, default=10)
    last_adjusted_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # Relationships
    product: Mapped["Product"] = relationship(  # type: ignore[name-defined]
        "Product",
        back_populates="inventories",
        foreign_keys=[product_id],
    )
    variant: Mapped[Optional["ProductVariant"]] = relationship(  # type: ignore[name-defined]
        "ProductVariant",
        back_populates="inventories",
        foreign_keys=[variant_id],
    )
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

    Extends Base directly — no soft-delete, records are permanent by design.

    Column semantics
    ----------------
    quantity      : signed delta — positive = added, negative = deducted
    quantity_before / quantity_after : snapshot of Inventory.quantity
    reference_type: "RECEIPT" | "PURCHASE_ORDER" | None
    reference_id  : UUID pointing to the source document (receipt, PO, etc.)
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
    variant_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("product_variants.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    inventory_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("inventory.id", ondelete="CASCADE"),
        nullable=False,
    )
    adjustment_type: Mapped[str] = mapped_column(adjustment_type_enum, nullable=False)

    # Signed delta: positive = stock added, negative = stock deducted
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    quantity_before: Mapped[int] = mapped_column(Integer, nullable=False)
    quantity_after: Mapped[int] = mapped_column(Integer, nullable=False)

    reason: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    # Source document linkage
    reference_type: Mapped[Optional[str]] = mapped_column(
        String(50), nullable=True,
        comment="RECEIPT | PURCHASE_ORDER | None",
    )
    reference_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True), nullable=True,
        comment="UUID of the source document (receipt, purchase order, etc.)",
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
