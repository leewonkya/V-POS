import re
from decimal import Decimal
from typing import List, Optional

from pydantic import BaseModel, EmailStr, field_serializer, field_validator


# ── Nested output schemas ──────────────────────────────────────────────────────

class ProductBriefOut(BaseModel):
    """Product summary shown inside SupplierDetailOut."""
    id: str
    name: str
    sku: str
    supply_price: Decimal
    is_primary: bool

    model_config = {"from_attributes": True}

    @field_serializer("supply_price")
    def serialize_decimal(self, v: Decimal) -> str:
        return str(v)


class SupplierBriefOut(BaseModel):
    """Supplier summary shown inside ProductOut."""
    id: str
    name: str
    phone: str
    supply_price: Decimal
    is_primary: bool

    model_config = {"from_attributes": True}

    @field_serializer("supply_price")
    def serialize_decimal(self, v: Decimal) -> str:
        return str(v)


# ── Supplier request schemas ───────────────────────────────────────────────────

class SupplierCreate(BaseModel):
    name: str
    contact_person: Optional[str] = None
    phone: str
    email: Optional[EmailStr] = None
    address: Optional[str] = None
    tax_code: Optional[str] = None
    notes: Optional[str] = None
    is_active: bool = True

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        cleaned = re.sub(r"[\s\-\.\(\)]", "", v)
        if not re.match(r"^\+?\d{7,15}$", cleaned):
            raise ValueError(
                "Invalid phone number. Use 7–15 digits (optionally starting with +)."
            )
        return cleaned

    @field_validator("tax_code")
    @classmethod
    def validate_tax_code(cls, v: Optional[str]) -> Optional[str]:
        if v is not None:
            v = v.strip()
            if len(v) == 0:
                return None
        return v


class SupplierUpdate(BaseModel):
    name: Optional[str] = None
    contact_person: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    address: Optional[str] = None
    tax_code: Optional[str] = None
    notes: Optional[str] = None
    is_active: Optional[bool] = None

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        cleaned = re.sub(r"[\s\-\.\(\)]", "", v)
        if not re.match(r"^\+?\d{7,15}$", cleaned):
            raise ValueError("Invalid phone number format")
        return v


# ── Supplier response schemas ──────────────────────────────────────────────────

class SupplierListOut(BaseModel):
    id: str
    name: str
    contact_person: Optional[str] = None
    phone: str
    email: Optional[str] = None
    tax_code: Optional[str] = None
    is_active: bool
    product_count: int = 0
    created_at: str

    model_config = {"from_attributes": True}


class SupplierDetailOut(BaseModel):
    id: str
    name: str
    contact_person: Optional[str] = None
    phone: str
    email: Optional[str] = None
    address: Optional[str] = None
    tax_code: Optional[str] = None
    notes: Optional[str] = None
    is_active: bool
    products: List[ProductBriefOut] = []
    created_at: str
    updated_at: str

    model_config = {"from_attributes": True}


# ── Product-Supplier link schemas ─────────────────────────────────────────────

class ProductSupplierLink(BaseModel):
    """Body for POST /products/{id}/suppliers — link a supplier to a product."""
    supplier_id: str  # UUID string
    supply_price: Decimal
    is_primary: bool = False

    @field_validator("supply_price")
    @classmethod
    def price_non_negative(cls, v: Decimal) -> Decimal:
        if v < 0:
            raise ValueError("supply_price cannot be negative")
        return v


class ProductSupplierOut(BaseModel):
    """Response for a single product-supplier link."""
    product_id: str
    supplier_id: str
    supplier_name: str
    supply_price: Decimal
    is_primary: bool
    created_at: str

    @field_serializer("supply_price")
    def serialize_decimal(self, v: Decimal) -> str:
        return str(v)
