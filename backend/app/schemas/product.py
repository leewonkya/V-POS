from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, field_serializer, field_validator, model_validator


# ── Allowed units ─────────────────────────────────────────────────────────────

ALLOWED_UNITS = {"PCS", "KG", "BOX", "LITER", "METER", "PACK", "DOZEN", "SET"}


# ════════════════════════════════════════════════════════════════════════════════
# Category schemas
# ════════════════════════════════════════════════════════════════════════════════

class CategoryCreate(BaseModel):
    name: str
    description: Optional[str] = None
    parent_id: Optional[str] = None  # UUID string


class CategoryUpdate(BaseModel):
    name: Optional[str] = None
    description: Optional[str] = None
    parent_id: Optional[str] = None


class CategoryOut(BaseModel):
    id: str
    name: str
    description: Optional[str] = None
    parent_id: Optional[str] = None
    children: List["CategoryOut"] = []

    model_config = {"from_attributes": True}


CategoryOut.model_rebuild()  # required for self-referential schema


class CategoryFlatOut(BaseModel):
    """Flat representation (no children nesting) — used inside ProductOut."""

    id: str
    name: str
    parent_id: Optional[str] = None

    model_config = {"from_attributes": True}


# ════════════════════════════════════════════════════════════════════════════════
# Product schemas
# ════════════════════════════════════════════════════════════════════════════════

class ProductCreate(BaseModel):
    name: str
    sku: Optional[str] = None  # auto-generated as PRD-XXXXXX if omitted
    barcode: Optional[str] = None
    description: Optional[str] = None
    category_id: Optional[str] = None  # UUID string
    cost_price: Decimal
    selling_price: Decimal
    image_url: Optional[str] = None
    unit: str = "PCS"
    is_active: bool = True

    @field_validator("unit")
    @classmethod
    def validate_unit(cls, v: str) -> str:
        v = v.upper()
        if v not in ALLOWED_UNITS:
            raise ValueError(f"Unit must be one of: {', '.join(sorted(ALLOWED_UNITS))}")
        return v

    @field_validator("cost_price", "selling_price")
    @classmethod
    def price_non_negative(cls, v: Decimal) -> Decimal:
        if v < 0:
            raise ValueError("Price cannot be negative")
        return v

    @model_validator(mode="after")
    def warn_selling_below_cost(self) -> "ProductCreate":
        # Per spec: warn but do NOT block
        if self.selling_price < self.cost_price:
            # Warning is logged at service layer; schema just passes through
            pass
        return self


class ProductUpdate(BaseModel):
    name: Optional[str] = None
    barcode: Optional[str] = None
    description: Optional[str] = None
    category_id: Optional[str] = None
    cost_price: Optional[Decimal] = None
    selling_price: Optional[Decimal] = None
    image_url: Optional[str] = None
    unit: Optional[str] = None
    is_active: Optional[bool] = None

    @field_validator("unit")
    @classmethod
    def validate_unit(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        v = v.upper()
        if v not in ALLOWED_UNITS:
            raise ValueError(f"Unit must be one of: {', '.join(sorted(ALLOWED_UNITS))}")
        return v

    @field_validator("cost_price", "selling_price")
    @classmethod
    def price_non_negative(cls, v: Optional[Decimal]) -> Optional[Decimal]:
        if v is not None and v < 0:
            raise ValueError("Price cannot be negative")
        return v


class ProductOut(BaseModel):
    id: str
    name: str
    sku: str
    barcode: Optional[str] = None
    description: Optional[str] = None
    category_id: Optional[str] = None
    category: Optional[CategoryFlatOut] = None
    cost_price: Decimal
    selling_price: Decimal
    image_url: Optional[str] = None
    unit: str
    is_active: bool
    created_at: str
    updated_at: str

    model_config = {"from_attributes": True}

    @field_serializer("cost_price", "selling_price")
    def serialize_decimal(self, v: Decimal) -> str:
        return str(v)


class ProductListOut(BaseModel):
    """Lightweight list item — no heavy nested data."""

    id: str
    name: str
    sku: str
    barcode: Optional[str] = None
    category_id: Optional[str] = None
    category_name: Optional[str] = None
    cost_price: Decimal
    selling_price: Decimal
    unit: str
    is_active: bool
    created_at: str

    model_config = {"from_attributes": True}

    @field_serializer("cost_price", "selling_price")
    def serialize_decimal(self, v: Decimal) -> str:
        return str(v)
