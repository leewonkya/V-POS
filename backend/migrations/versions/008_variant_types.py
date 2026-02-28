"""Add variant_types and variant_type_values tables

Revision ID: 008
Revises: 007
Create Date: 2026-02-28

New tables
----------
variant_types        — dimension catalog (SIZE, COLOR, GRADE, …)
                       code is the JSONB key in ProductVariant.attributes
variant_type_values  — predefined options for select-style types

These tables power the FE Variant Builder form:
  GET /products/{id}?include=variant_schema
  → { code, name, input_type, values: [str, ...] }[]
"""

from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "008"
down_revision: Union[str, None] = "007"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # ── variant_types ──────────────────────────────────────────────────────────
    op.create_table(
        "variant_types",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column("code", sa.String(50), nullable=False),
        sa.Column("name", sa.String(100), nullable=False),
        sa.Column(
            "input_type",
            sa.String(20),
            nullable=False,
            server_default="text",
            comment="select | text | number",
        ),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        # BaseModel fields
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("code", name="uq_variant_types_code"),
    )
    op.create_index("ix_variant_types_id", "variant_types", ["id"])
    op.create_index("ix_variant_types_code", "variant_types", ["code"])
    op.create_index("ix_variant_types_sort_order", "variant_types", ["sort_order"])

    # ── variant_type_values ────────────────────────────────────────────────────
    op.create_table(
        "variant_type_values",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column(
            "variant_type_id",
            postgresql.UUID(as_uuid=True),
            sa.ForeignKey("variant_types.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("code", sa.String(50), nullable=True),
        sa.Column("label", sa.String(100), nullable=False),
        sa.Column("value", sa.String(100), nullable=False),
        sa.Column("sort_order", sa.Integer(), nullable=False, server_default="0"),
        sa.Column("is_active", sa.Boolean(), nullable=False, server_default="true"),
        # BaseModel fields
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("is_deleted", sa.Boolean(), nullable=False, server_default="false"),
        sa.Column("deleted_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_variant_type_values_id", "variant_type_values", ["id"])
    op.create_index(
        "ix_variant_type_values_type_id",
        "variant_type_values",
        ["variant_type_id"],
    )
    op.create_index(
        "ix_variant_type_values_sort_order",
        "variant_type_values",
        ["sort_order"],
    )


def downgrade() -> None:
    op.drop_index("ix_variant_type_values_sort_order", table_name="variant_type_values")
    op.drop_index("ix_variant_type_values_type_id", table_name="variant_type_values")
    op.drop_index("ix_variant_type_values_id", table_name="variant_type_values")
    op.drop_table("variant_type_values")

    op.drop_index("ix_variant_types_sort_order", table_name="variant_types")
    op.drop_index("ix_variant_types_code", table_name="variant_types")
    op.drop_index("ix_variant_types_id", table_name="variant_types")
    op.drop_table("variant_types")
