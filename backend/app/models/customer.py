"""
Customer domain model.

customer_group uses a PostgreSQL native ENUM type.
is_guest=True marks the default walk-in "Guest" record (created by seed).
"""

from decimal import Decimal
from typing import Optional

from sqlalchemy import Boolean, Enum as SAEnum, Numeric, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel

# PostgreSQL ENUM — create_type=False because migration handles DDL
customer_group_enum = SAEnum(
    "REGULAR", "VIP", "WHOLESALE",
    name="customer_group_enum",
    create_constraint=True,
)


class Customer(BaseModel):
    """
    Retail customer with loyalty programme support.

    Business rules (enforced at service layer):
      - phone is unique across non-deleted customers
      - loyalty_points: +1 per 10,000 VND spent (Receipt module)
      - VIP auto-upgrade: total_spent >= 5,000,000 VND → group = VIP
      - is_guest=True record cannot be deleted
    """

    __tablename__ = "customers"

    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    phone: Mapped[str] = mapped_column(String(50), nullable=False, unique=True, index=True)
    email: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    customer_group: Mapped[str] = mapped_column(
        customer_group_enum, nullable=False, default="REGULAR"
    )
    loyalty_points: Mapped[int] = mapped_column(nullable=False, default=0)
    total_spent: Mapped[Decimal] = mapped_column(
        Numeric(12, 2), nullable=False, default=Decimal("0.00")
    )
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_guest: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
