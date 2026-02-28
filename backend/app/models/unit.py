"""
Unit catalog model.

Unit — a manageable catalog of unit-of-measure values (PCS, KG, BOX, etc.).
Products reference unit by name string (backward compatible), but this table
provides the managed source of truth for valid unit names.
"""

from typing import Optional

from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import BaseModel


class Unit(BaseModel):
    __tablename__ = "units"

    name: Mapped[str] = mapped_column(String(30), unique=True, nullable=False, index=True)
    description: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
