"""Add receipts, receipt_items, payment_transactions tables

Revision ID: 006
Revises: 005
Create Date: 2026-02-28

Tables
------
receipts             — POS transactions (one per sale)
receipt_items        — line items with product snapshots
payment_transactions — payment legs (CASH/CARD/TRANSFER/MIXED/REFUND)

Enums
-----
payment_method_enum  — CASH | CARD | TRANSFER | MIXED
payment_status_enum  — PENDING | PAID | REFUNDED
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "006"
down_revision: Union[str, None] = "005"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

payment_method_enum = postgresql.ENUM(
    "CASH", "CARD", "TRANSFER", "MIXED",
    name="payment_method_enum",
)
payment_status_enum = postgresql.ENUM(
    "PENDING", "PAID", "REFUNDED",
    name="payment_status_enum",
)


def upgrade() -> None:
    payment_method_enum.create(op.get_bind())
    payment_status_enum.create(op.get_bind())

    # ── receipts ───────────────────────────────────────────────────────────────
    op.create_table(
        "receipts",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("receipt_number", sa.String(30), nullable=False),
        sa.Column(
            "customer_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("customers.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        # Amounts
        sa.Column("subtotal", sa.Numeric(12, 2), nullable=False),
        sa.Column("discount_amount", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("tax_amount", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("final_amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("amount_paid", sa.Numeric(12, 2), nullable=False),
        sa.Column("change_given", sa.Numeric(12, 2), nullable=False, server_default="0"),
        # Payment
        sa.Column(
            "payment_method",
            postgresql.ENUM("CASH", "CARD", "TRANSFER", "MIXED",
                            name="payment_method_enum", create_type=False),
            nullable=False,
        ),
        sa.Column(
            "payment_status",
            postgresql.ENUM("PENDING", "PAID", "REFUNDED",
                            name="payment_status_enum", create_type=False),
            nullable=False,
            server_default="PAID",
        ),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "created_by",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("users.id", ondelete="RESTRICT"),
            nullable=False,
        ),
        # BaseModel fields
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("receipt_number", name="uq_receipts_receipt_number"),
    )
    op.create_index("ix_receipts_id", "receipts", ["id"])
    op.create_index("ix_receipts_receipt_number", "receipts", ["receipt_number"])
    op.create_index("ix_receipts_customer_id", "receipts", ["customer_id"])
    op.create_index("ix_receipts_created_at", "receipts", ["created_at"])
    op.create_index("ix_receipts_payment_status", "receipts", ["payment_status"])

    # ── receipt_items ──────────────────────────────────────────────────────────
    op.create_table(
        "receipt_items",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "receipt_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("receipts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column(
            "product_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("products.id", ondelete="SET NULL"),
            nullable=True,
        ),
        # Product snapshots — immutable at sale time
        sa.Column("product_name", sa.String(255), nullable=False),
        sa.Column("product_sku", sa.String(100), nullable=False),
        sa.Column("unit_price", sa.Numeric(12, 2), nullable=False),
        sa.Column("quantity", sa.Integer(), nullable=False),
        sa.Column("discount", sa.Numeric(12, 2), nullable=False, server_default="0"),
        sa.Column("subtotal", sa.Numeric(12, 2), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_receipt_items_id", "receipt_items", ["id"])
    op.create_index("ix_receipt_items_receipt_id", "receipt_items", ["receipt_id"])
    op.create_index("ix_receipt_items_product_id", "receipt_items", ["product_id"])

    # ── payment_transactions ───────────────────────────────────────────────────
    op.create_table(
        "payment_transactions",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "receipt_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("receipts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("amount", sa.Numeric(12, 2), nullable=False),
        sa.Column("payment_method", sa.String(20), nullable=False,
                  comment="CASH | CARD | TRANSFER | REFUND"),
        sa.Column("transaction_ref", sa.String(100), nullable=True),
        sa.Column("status", sa.String(20), nullable=False, server_default="'SUCCESS'"),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_payment_transactions_id", "payment_transactions", ["id"])
    op.create_index("ix_payment_transactions_receipt_id", "payment_transactions", ["receipt_id"])


def downgrade() -> None:
    op.drop_index("ix_payment_transactions_receipt_id", table_name="payment_transactions")
    op.drop_index("ix_payment_transactions_id", table_name="payment_transactions")
    op.drop_table("payment_transactions")

    op.drop_index("ix_receipt_items_product_id", table_name="receipt_items")
    op.drop_index("ix_receipt_items_receipt_id", table_name="receipt_items")
    op.drop_index("ix_receipt_items_id", table_name="receipt_items")
    op.drop_table("receipt_items")

    op.drop_index("ix_receipts_payment_status", table_name="receipts")
    op.drop_index("ix_receipts_created_at", table_name="receipts")
    op.drop_index("ix_receipts_customer_id", table_name="receipts")
    op.drop_index("ix_receipts_receipt_number", table_name="receipts")
    op.drop_index("ix_receipts_id", table_name="receipts")
    op.drop_table("receipts")

    payment_status_enum.drop(op.get_bind())
    payment_method_enum.drop(op.get_bind())
