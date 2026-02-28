"""
Product domain models.

Category  — self-referential adjacency list (parent / children)
Product   — links to Category; many-to-many Supplier via ProductSupplier
"""

import uuid
from decimal import Decimal
from typing import List, Optional

from sqlalchemy import Boolean, Numeric, String, Text, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import BaseModel


# ── Category ──────────────────────────────────────────────────────────────────

class Category(BaseModel):
    """
    Self-referential category tree (unlimited depth).

    parent_id = None  →  root category
    parent_id = <uuid> →  sub-category
    """

    __tablename__ = "categories"

    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    parent_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    # ── Self-referential adjacency list ───────────────────────────────────────
    # "Category.id" resolved lazily by SQLAlchemy string evaluation
    parent: Mapped[Optional["Category"]] = relationship(
        "Category",
        back_populates="children",
        remote_side="Category.id",
        foreign_keys="[Category.parent_id]",
        uselist=False,
    )
    children: Mapped[List["Category"]] = relationship(
        "Category",
        back_populates="parent",
        foreign_keys="[Category.parent_id]",
    )
    products: Mapped[List["Product"]] = relationship(
        "Product",
        back_populates="category",
        foreign_keys="[Product.category_id]",
    )


# ── Product ───────────────────────────────────────────────────────────────────

class Product(BaseModel):
    """
    Sellable product.

    - SKU auto-generated as PRD-XXXXXX if not provided.
    - selling_price should be >= cost_price (warning only, not blocked).
    - Supplier many-to-many relationship added in Module 3 (product_suppliers table).
    """

    __tablename__ = "products"

    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    sku: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False, index=True
    )
    barcode: Mapped[Optional[str]] = mapped_column(
        String(100), unique=True, nullable=True, index=True
    )
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    category_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("categories.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    cost_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00")
    )
    selling_price: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00")
    )
    image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    unit: Mapped[str] = mapped_column(String(20), nullable=False, default="PCS")
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    # ── Relationships ─────────────────────────────────────────────────────────
    category: Mapped[Optional[Category]] = relationship(
        "Category",
        back_populates="products",
        foreign_keys=[category_id],
    )
    # Association objects linking to Supplier (defined in supplier.py)
    product_suppliers: Mapped[List["ProductSupplier"]] = relationship(  # type: ignore[name-defined]
        "ProductSupplier",
        back_populates="product",
        cascade="all, delete-orphan",
    )
    # Inventory rows — one for base product + one per variant (defined in inventory.py)
    inventories: Mapped[List["Inventory"]] = relationship(  # type: ignore[name-defined]
        "Inventory",
        back_populates="product",
        cascade="all, delete-orphan",
        foreign_keys="[Inventory.product_id]",
    )
    # Variants (defined in variant.py)
    variants: Mapped[List["ProductVariant"]] = relationship(  # type: ignore[name-defined]
        "ProductVariant",
        back_populates="product",
        cascade="all, delete-orphan",
    )
