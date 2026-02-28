"""
Receipt domain models.

Receipt            — one POS transaction (the "bill").
ReceiptItem        — line items; snapshots product data at sale time (immutable).
PaymentTransaction — individual payment legs (CASH, CARD, TRANSFER).
                     Multiple rows per receipt when payment_method=MIXED.

All monetary columns use DECIMAL(12, 2) — never float.

Flow overview
-------------
Sale   → Receipt(PAID)   + ReceiptItems + PaymentTransaction(s) + StockAdjustment(SALE)
Refund → Receipt(REFUNDED) +              PaymentTransaction(REFUND) + StockAdjustment(SALE_REFUND)
"""

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import DateTime, Enum as SAEnum, ForeignKey, Integer, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BaseModel


# ── PostgreSQL ENUMs ───────────────────────────────────────────────────────────

payment_method_enum = SAEnum(
    "CASH", "CARD", "TRANSFER", "MIXED",
    name="payment_method_enum",
    create_constraint=True,
)

payment_status_enum = SAEnum(
    "PENDING", "PAID", "REFUNDED",
    name="payment_status_enum",
    create_constraint=True,
)


class Receipt(BaseModel):
    """
    A completed POS transaction.

    Business rules:
      - receipt_number is unique, auto-generated as REC-YYYYMMDD-NNNN
      - final_amount = subtotal - discount_amount + tax_amount
      - change_given = max(0, amount_paid - final_amount)
      - amount_paid must be >= final_amount (validated at service layer)
      - Guest customers do NOT earn loyalty points
      - Soft-delete is inherited but receipts should never be deleted —
        use REFUNDED status instead
    """

    __tablename__ = "receipts"

    receipt_number: Mapped[str] = mapped_column(
        String(30), unique=True, nullable=False, index=True
    )
    customer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("customers.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    # ── Amounts ───────────────────────────────────────────────────────────────
    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False,
        comment="Sum of all item subtotals",
    )
    discount_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00"),
        comment="Order-level discount",
    )
    tax_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00"),
    )
    final_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False,
        comment="subtotal - discount_amount + tax_amount",
    )
    amount_paid: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False,
        comment="Amount tendered by customer",
    )
    change_given: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00"),
        comment="Change returned to customer",
    )
    # ── Payment ───────────────────────────────────────────────────────────────
    payment_method: Mapped[str] = mapped_column(payment_method_enum, nullable=False)
    payment_status: Mapped[str] = mapped_column(
        payment_status_enum, nullable=False, default="PAID"
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    created_by: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("users.id", ondelete="RESTRICT"),
        nullable=False,
    )

    # ── Relationships ─────────────────────────────────────────────────────────
    customer: Mapped["Customer"] = relationship("Customer")  # type: ignore[name-defined]
    creator: Mapped["User"] = relationship("User")           # type: ignore[name-defined]
    items: Mapped[List["ReceiptItem"]] = relationship(
        "ReceiptItem",
        back_populates="receipt",
        cascade="all, delete-orphan",
    )
    payments: Mapped[List["PaymentTransaction"]] = relationship(
        "PaymentTransaction",
        back_populates="receipt",
        cascade="all, delete-orphan",
    )


class ReceiptItem(Base):
    """
    One line in a receipt.

    Extends Base directly — immutable, no soft-delete.
    Snapshots product name / SKU / unit_price at the moment of sale so that
    the receipt remains accurate even if the product is later updated.
    """

    __tablename__ = "receipt_items"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True
    )
    receipt_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("receipts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    product_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="SET NULL"),
        nullable=True,          # nullable so receipt survives product hard-delete
        index=True,
    )
    variant_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("product_variants.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    # ── Product snapshots (immutable at sale time) ─────────────────────────────
    product_name: Mapped[str] = mapped_column(String(255), nullable=False)
    product_sku: Mapped[str] = mapped_column(String(100), nullable=False)
    variant_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    unit_price: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    quantity: Mapped[int] = mapped_column(Integer, nullable=False)
    discount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00"),
        comment="Per-item discount amount",
    )
    subtotal: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False,
        comment="(unit_price * quantity) - discount",
    )

    receipt: Mapped["Receipt"] = relationship("Receipt", back_populates="items")


class PaymentTransaction(Base):
    """
    Individual payment leg for a receipt.

    One row for simple payments (CASH/CARD/TRANSFER).
    Multiple rows for MIXED payments.
    One row with method=REFUND for refund disbursements.
    """

    __tablename__ = "payment_transactions"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4, index=True
    )
    receipt_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("receipts.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    amount: Mapped[Decimal] = mapped_column(Numeric(12, 2), nullable=False)
    payment_method: Mapped[str] = mapped_column(
        String(20), nullable=False,
        comment="CASH | CARD | TRANSFER | REFUND",
    )
    transaction_ref: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True,
        comment="Card approval code, bank transfer reference, etc.",
    )
    status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="SUCCESS",
        comment="SUCCESS | FAILED | PENDING",
    )
    paid_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    receipt: Mapped["Receipt"] = relationship("Receipt", back_populates="payments")
