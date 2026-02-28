"""
ProductVariant Pydantic schemas.
"""

from datetime import datetime
from decimal import Decimal
from typing import Any, Optional
from uuid import UUID

from pydantic import BaseModel, Field


class VariantCreate(BaseModel):
    name: str = Field(..., max_length=255, description="e.g. 'S / Red'")
    sku: Optional[str] = Field(
        default=None, max_length=100,
        description="Auto-generated as {parent_sku}-{XXXX} if omitted",
    )
    barcode: Optional[str] = Field(default=None, max_length=100)
    attributes: Optional[dict[str, Any]] = Field(
        default=None,
        description='e.g. {"size": "S", "color": "Red"}',
    )
    cost_price: Optional[Decimal] = Field(
        default=None, ge=0,
        description="NULL = inherit from parent product",
    )
    selling_price: Optional[Decimal] = Field(
        default=None, ge=0,
        description="NULL = inherit from parent product",
    )
    unit: Optional[str] = Field(
        default=None, max_length=20,
        description="NULL = inherit from parent product",
    )
    is_active: bool = True


class VariantUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=255)
    sku: Optional[str] = Field(default=None, max_length=100)
    barcode: Optional[str] = Field(default=None, max_length=100)
    attributes: Optional[dict[str, Any]] = None
    cost_price: Optional[Decimal] = Field(default=None, ge=0)
    selling_price: Optional[Decimal] = Field(default=None, ge=0)
    unit: Optional[str] = Field(default=None, max_length=20)
    is_active: Optional[bool] = None


class VariantOut(BaseModel):
    id: UUID
    product_id: UUID
    name: str
    sku: str
    barcode: Optional[str]
    attributes: Optional[dict[str, Any]]
    cost_price: Optional[str]      # Decimal → str
    selling_price: Optional[str]   # Decimal → str
    unit: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
