"""
Supplier domain models.

Supplier          — vendor/supplier entity
ProductSupplier   — association object (Product ↔ Supplier) with supply_price
"""

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import Boolean, DateTime, Numeric, String, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, BaseModel


# ── ProductSupplier (association object) ──────────────────────────────────────

class ProductSupplier(Base):
    """
    Links a Product to a Supplier with extra data (supply_price, is_primary).

    Composite PK: (product_id, supplier_id).
    Created/removed via POST /products/{id}/suppliers and DELETE /products/{id}/suppliers/{sid}.
    """

    __tablename__ = "product_suppliers"

    product_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("products.id", ondelete="CASCADE"),
        primary_key=True,
    )
    supplier_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("suppliers.id", ondelete="CASCADE"),
        primary_key=True,
    )
    supply_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00")
    )
    is_primary: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        default=lambda: datetime.now(timezone.utc),
        nullable=False,
    )

    # ── Relationships (string refs to avoid circular imports) ─────────────────
    product: Mapped["Product"] = relationship(  # type: ignore[name-defined]
        "Product", back_populates="product_suppliers"
    )
    supplier: Mapped["Supplier"] = relationship(
        "Supplier", back_populates="product_suppliers"
    )


# ── Supplier ──────────────────────────────────────────────────────────────────

class Supplier(BaseModel):
    """Vendor / purchase supplier."""

    __tablename__ = "suppliers"

    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    contact_person: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    phone: Mapped[str] = mapped_column(String(50), nullable=False, index=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    tax_code: Mapped[Optional[str]] = mapped_column(
        String(50), unique=True, nullable=True, index=True
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    product_suppliers: Mapped[List[ProductSupplier]] = relationship(
        "ProductSupplier",
        back_populates="supplier",
        cascade="all, delete-orphan",
    )
