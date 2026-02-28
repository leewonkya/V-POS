"""Add inventory and stock_adjustments tables

Revision ID: 005
Revises: 004
Create Date: 2026-02-28

Stock flow types
----------------
INBOUND  (adds stock) : PURCHASE, INITIAL, SALE_REFUND
OUTBOUND (deducts)    : SALE, DISPOSAL, SUPPLIER_RETURN
SIGNED   (± manual)   : ADJUSTMENT

reference_type column : "RECEIPT" | "PURCHASE_ORDER" | NULL
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "005"
down_revision: Union[str, None] = "004"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

# PostgreSQL native ENUM
adjustment_type_enum = postgresql.ENUM(
    "PURCHASE",        # Inbound: received from supplier
    "INITIAL",         # Inbound: opening stock setup
    "SALE_REFUND",     # Inbound: customer return (automated)
    "ADJUSTMENT",      # Manual correction (signed quantity)
    "SALE",            # Outbound: POS sale (automated)
    "DISPOSAL",        # Outbound: loss / damage / expiry
    "SUPPLIER_RETURN", # Outbound: goods returned to supplier
    name="adjustment_type_enum",
)


def upgrade() -> None:
    # Create ENUM type first
    adjustment_type_enum.create(op.get_bind())

    # ── inventory ──────────────────────────────────────────────────────────────
    op.create_table(
        "inventory",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "product_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("products.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("quantity", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("low_stock_threshold", sa.Integer(), nullable=False, server_default="10"),
        sa.Column("last_adjusted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("product_id", name="uq_inventory_product_id"),
    )
    op.create_index("ix_inventory_id", "inventory", ["id"])
    op.create_index("ix_inventory_product_id", "inventory", ["product_id"])

    # ── stock_adjustments ──────────────────────────────────────────────────────
    op.create_table(
        "stock_adjustments",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "product_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("products.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "inventory_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("inventory.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "adjustment_type",
            postgresql.ENUM(
                "PURCHASE", "INITIAL", "SALE_REFUND",
                "ADJUSTMENT",
                "SALE", "DISPOSAL", "SUPPLIER_RETURN",
                name="adjustment_type_enum",
                create_type=False,  # already created above
            ),
            nullable=False,
        ),
        # Signed delta: positive = added, negative = deducted
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("quantity_before", sa.Integer(), nullable=False),
        sa.Column("quantity_after", sa.Integer(), nullable=False),
        sa.Column("reason", sa.Text(), nullable=True),
        # Source document link
        sa.Column("reference_type", sa.String(50), nullable=True,
                  comment="RECEIPT | PURCHASE_ORDER | NULL"),
        sa.Column("reference_id", postgresql.UUID(as_uuid=True), nullable=True,
                  comment="UUID of the linked document"),
        sa.Column(
            "created_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="SET NULL"),
            nullable=False,
        ),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_stock_adjustments_id", "stock_adjustments", ["id"])
    op.create_index("ix_stock_adjustments_product_id", "stock_adjustments", ["product_id"])
    op.create_index("ix_stock_adjustments_created_at", "stock_adjustments", ["created_at"])
    # Index for looking up all movements linked to a receipt or PO
    op.create_index(
        "ix_stock_adjustments_reference",
        "stock_adjustments",
        ["reference_type", "reference_id"],
    )


def downgrade() -> None:
    op.drop_index("ix_stock_adjustments_reference", table_name="stock_adjustments")
    op.drop_index("ix_stock_adjustments_created_at", table_name="stock_adjustments")
    op.drop_index("ix_stock_adjustments_product_id", table_name="stock_adjustments")
    op.drop_index("ix_stock_adjustments_id", table_name="stock_adjustments")
    op.drop_table("stock_adjustments")

    op.drop_index("ix_inventory_product_id", table_name="inventory")
    op.drop_index("ix_inventory_id", table_name="inventory")
    op.drop_table("inventory")

    adjustment_type_enum.drop(op.get_bind())
