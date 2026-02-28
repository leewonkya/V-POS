"""
Receipt Pydantic schemas.
"""

import math
from datetime import datetime
from decimal import Decimal
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator, model_validator


VALID_PAYMENT_METHODS = {"CASH", "CARD", "TRANSFER", "MIXED"}
VALID_SINGLE_METHODS = {"CASH", "CARD", "TRANSFER"}  # no MIXED for individual payment legs


# ── Request schemas ────────────────────────────────────────────────────────────

class SaleItemIn(BaseModel):
    """One line item in a sale."""

    product_id: UUID
    variant_id: Optional[UUID] = Field(
        default=None,
        description="Variant ID — omit for base product, provide for a specific variant",
    )
    quantity: int = Field(..., ge=1)
    discount: Decimal = Field(
        default=Decimal("0.00"), ge=0,
        description="Per-item discount amount (not percentage)",
    )


class PaymentIn(BaseModel):
    """
    Individual payment leg — required when payment_method=MIXED.
    Each entry is one payment method with its amount.
    """

    payment_method: str = Field(..., description="CASH | CARD | TRANSFER")
    amount: Decimal = Field(..., gt=0)
    transaction_ref: Optional[str] = Field(default=None, max_length=100)

    @field_validator("payment_method")
    @classmethod
    def validate_method(cls, v: str) -> str:
        upper = v.upper()
        if upper not in VALID_SINGLE_METHODS:
            raise ValueError(f"payment_method must be one of: {', '.join(sorted(VALID_SINGLE_METHODS))}")
        return upper


class CreateSaleRequest(BaseModel):
    """
    POST /api/v1/receipts — create a new sale.

    Payment rules:
      CASH      → amount_paid >= final_amount required; change is returned
      CARD/TRANSFER → amount_paid should equal final_amount
      MIXED     → payments[] must be provided; sum must equal final_amount
    """

    customer_id: Optional[UUID] = Field(
        default=None,
        description="Omit to use the default Guest customer",
    )
    items: list[SaleItemIn] = Field(..., min_length=1)
    discount_amount: Decimal = Field(
        default=Decimal("0.00"), ge=0,
        description="Order-level discount applied after item subtotals",
    )
    tax_amount: Decimal = Field(default=Decimal("0.00"), ge=0)
    payment_method: str = Field(..., description="CASH | CARD | TRANSFER | MIXED")
    amount_paid: Decimal = Field(..., gt=0, description="Total amount tendered")
    payments: Optional[list[PaymentIn]] = Field(
        default=None,
        description="Required when payment_method=MIXED",
    )
    notes: Optional[str] = Field(default=None, max_length=500)
    transaction_ref: Optional[str] = Field(
        default=None, max_length=100,
        description="Card approval code or bank reference (CARD/TRANSFER only)",
    )

    @field_validator("payment_method")
    @classmethod
    def validate_payment_method(cls, v: str) -> str:
        upper = v.upper()
        if upper not in VALID_PAYMENT_METHODS:
            raise ValueError(f"payment_method must be one of: {', '.join(sorted(VALID_PAYMENT_METHODS))}")
        return upper

    @model_validator(mode="after")
    def validate_mixed_payments(self) -> "CreateSaleRequest":
        if self.payment_method == "MIXED":
            if not self.payments:
                raise ValueError("payments[] is required when payment_method=MIXED")
            total = sum(p.amount for p in self.payments)
            if total != self.amount_paid:
                raise ValueError(
                    f"Sum of payments ({total}) must equal amount_paid ({self.amount_paid})"
                )
        return self


class RefundRequest(BaseModel):
    """POST /api/v1/receipts/{id}/refund — process a full refund."""

    reason: Optional[str] = Field(default=None, max_length=500)


# ── Response schemas ───────────────────────────────────────────────────────────

class PaymentTransactionOut(BaseModel):
    id: UUID
    amount: str             # Decimal serialised as string
    payment_method: str
    transaction_ref: Optional[str]
    status: str
    paid_at: datetime

    model_config = {"from_attributes": True}


class ReceiptItemOut(BaseModel):
    id: UUID
    product_id: Optional[UUID]
    product_name: str
    product_sku: str
    unit_price: str         # Decimal → str
    quantity: int
    discount: str           # Decimal → str
    subtotal: str           # Decimal → str

    model_config = {"from_attributes": True}


class ReceiptListOut(BaseModel):
    """Compact row for the paginated list."""

    id: UUID
    receipt_number: str
    customer_id: UUID
    customer_name: str
    final_amount: str
    payment_method: str
    payment_status: str
    created_at: datetime

    model_config = {"from_attributes": True}


class ReceiptDetailOut(BaseModel):
    """Full receipt with items and payment transactions."""

    id: UUID
    receipt_number: str
    customer_id: UUID
    customer_name: str
    subtotal: str
    discount_amount: str
    tax_amount: str
    final_amount: str
    amount_paid: str
    change_given: str
    payment_method: str
    payment_status: str
    notes: Optional[str]
    created_by: UUID
    created_at: datetime
    updated_at: datetime
    items: list[ReceiptItemOut]
    payments: list[PaymentTransactionOut]

    model_config = {"from_attributes": True}
