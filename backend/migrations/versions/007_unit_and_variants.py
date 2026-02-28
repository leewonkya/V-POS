"""Add units, product_variants tables; extend inventory + stock_adjustments + receipt_items

Revision ID: 007
Revises: 006
Create Date: 2026-02-28

New tables
----------
units            — managed unit-of-measure catalog (PCS, KG, BOX, …)
product_variants — attribute-based variants per product (own SKU, price, inventory)

Modified tables
---------------
inventory        — add variant_id (nullable FK → product_variants); replace UNIQUE(product_id)
                   with two partial unique indexes for base vs variant stock rows
stock_adjustments — add variant_id (nullable FK → product_variants, SET NULL on delete)
receipt_items    — add variant_id (nullable FK → product_variants, SET NULL) + variant_name

Partial unique indexes on inventory
------------------------------------
  inventory_product_no_variant : UNIQUE (product_id) WHERE variant_id IS NULL
  inventory_variant_unique     : UNIQUE (variant_id) WHERE variant_id IS NOT NULL
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "007"
down_revision: Union[str, None] = "006"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── 1. units ───────────────────────────────────────────────────────────────
    op.create_table(
        "units",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("name", sa.String(30), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name", name="uq_units_name"),
    )
    op.create_index("ix_units_id", "units", ["id"])
    op.create_index("ix_units_name", "units", ["name"])

    # ── 2. product_variants ────────────────────────────────────────────────────
    op.create_table(
        "product_variants",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "product_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("products.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("name", sa.String(255), nullable=False),
        sa.Column("sku", sa.String(100), nullable=False),
        sa.Column("barcode", sa.String(100), nullable=True),
        sa.Column("attributes", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
        # NULL = inherit from parent product
        sa.Column("cost_price", sa.Numeric(12, 2), nullable=True),
        sa.Column("selling_price", sa.Numeric(12, 2), nullable=True),
        sa.Column("unit", sa.String(20), nullable=True),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        # BaseModel fields
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("sku", name="uq_product_variants_sku"),
        sa.UniqueConstraint("barcode", name="uq_product_variants_barcode"),
    )
    op.create_index("ix_product_variants_id", "product_variants", ["id"])
    op.create_index("ix_product_variants_product_id", "product_variants", ["product_id"])
    op.create_index("ix_product_variants_sku", "product_variants", ["sku"])
    op.create_index("ix_product_variants_barcode", "product_variants", ["barcode"])

    # ── 3. inventory — add variant_id column ───────────────────────────────────
    op.add_column(
        "inventory",
        sa.Column(
            "variant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("product_variants.id", ondelete="CASCADE"),
            nullable=True,
        ),
    )
    op.create_index("ix_inventory_variant_id", "inventory", ["variant_id"])

    # ── 4. Drop the old UNIQUE(product_id) constraint ─────────────────────────
    op.drop_constraint("uq_inventory_product_id", "inventory", type_="unique")

    # ── 5. Add partial unique index: base product stock (variant_id IS NULL) ───
    op.execute(
        """
        CREATE UNIQUE INDEX inventory_product_no_variant
        ON inventory (product_id)
        WHERE variant_id IS NULL
          AND is_deleted = false
        """
    )

    # ── 6. Add partial unique index: variant stock (variant_id IS NOT NULL) ────
    op.execute(
        """
        CREATE UNIQUE INDEX inventory_variant_unique
        ON inventory (variant_id)
        WHERE variant_id IS NOT NULL
          AND is_deleted = false
        """
    )

    # ── 7. stock_adjustments — add variant_id (SET NULL on delete) ─────────────
    op.add_column(
        "stock_adjustments",
        sa.Column(
            "variant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("product_variants.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.create_index("ix_stock_adjustments_variant_id", "stock_adjustments", ["variant_id"])

    # ── 8. receipt_items — add variant_id + variant_name ──────────────────────
    op.add_column(
        "receipt_items",
        sa.Column(
            "variant_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("product_variants.id", ondelete="SET NULL"),
            nullable=True,
        ),
    )
    op.add_column(
        "receipt_items",
        sa.Column("variant_name", sa.String(255), nullable=True),
    )
    op.create_index("ix_receipt_items_variant_id", "receipt_items", ["variant_id"])


def downgrade() -> None:
    # ── receipt_items ──────────────────────────────────────────────────────────
    op.drop_index("ix_receipt_items_variant_id", table_name="receipt_items")
    op.drop_column("receipt_items", "variant_name")
    op.drop_column("receipt_items", "variant_id")

    # ── stock_adjustments ──────────────────────────────────────────────────────
    op.drop_index("ix_stock_adjustments_variant_id", table_name="stock_adjustments")
    op.drop_column("stock_adjustments", "variant_id")

    # ── inventory — restore original unique constraint ─────────────────────────
    op.execute("DROP INDEX IF EXISTS inventory_variant_unique")
    op.execute("DROP INDEX IF EXISTS inventory_product_no_variant")
    op.drop_index("ix_inventory_variant_id", table_name="inventory")
    op.drop_column("inventory", "variant_id")
    op.create_unique_constraint("uq_inventory_product_id", "inventory", ["product_id"])

    # ── product_variants ───────────────────────────────────────────────────────
    op.drop_index("ix_product_variants_barcode", table_name="product_variants")
    op.drop_index("ix_product_variants_sku", table_name="product_variants")
    op.drop_index("ix_product_variants_product_id", table_name="product_variants")
    op.drop_index("ix_product_variants_id", table_name="product_variants")
    op.drop_table("product_variants")

    # ── units ──────────────────────────────────────────────────────────────────
    op.drop_index("ix_units_name", table_name="units")
    op.drop_index("ix_units_id", table_name="units")
    op.drop_table("units")
