import re
from decimal import Decimal
from typing import Literal, Optional

from pydantic import BaseModel, EmailStr, field_serializer, field_validator

ALLOWED_GROUPS = {"REGULAR", "VIP", "WHOLESALE"}


# ── Request schemas ────────────────────────────────────────────────────────────

class CustomerCreate(BaseModel):
    name: str
    phone: str
    email: Optional[EmailStr] = None
    address: Optional[str] = None
    customer_group: str = "REGULAR"
    notes: Optional[str] = None

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: str) -> str:
        cleaned = re.sub(r"[\s\-\.\(\)]", "", v)
        if not re.match(r"^\+?\d{7,15}$", cleaned):
            raise ValueError("Invalid phone number (7–15 digits, optional leading +)")
        return cleaned

    @field_validator("customer_group")
    @classmethod
    def validate_group(cls, v: str) -> str:
        v = v.upper()
        if v not in ALLOWED_GROUPS:
            raise ValueError(f"customer_group must be one of: {', '.join(sorted(ALLOWED_GROUPS))}")
        return v


class CustomerUpdate(BaseModel):
    name: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[EmailStr] = None
    address: Optional[str] = None
    customer_group: Optional[str] = None
    notes: Optional[str] = None

    @field_validator("phone")
    @classmethod
    def validate_phone(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        cleaned = re.sub(r"[\s\-\.\(\)]", "", v)
        if not re.match(r"^\+?\d{7,15}$", cleaned):
            raise ValueError("Invalid phone number format")
        return v

    @field_validator("customer_group")
    @classmethod
    def validate_group(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        v = v.upper()
        if v not in ALLOWED_GROUPS:
            raise ValueError(f"customer_group must be one of: {', '.join(sorted(ALLOWED_GROUPS))}")
        return v


class LoyaltyAdjust(BaseModel):
    """Manually add or deduct loyalty points."""
    points: int   # positive = add, negative = deduct
    reason: Optional[str] = None


# ── Response schemas ───────────────────────────────────────────────────────────

class CustomerListOut(BaseModel):
    id: str
    name: str
    phone: str
    email: Optional[str] = None
    customer_group: str
    loyalty_points: int
    total_spent: Decimal
    is_guest: bool
    created_at: str

    model_config = {"from_attributes": True}

    @field_serializer("total_spent")
    def serialize_decimal(self, v: Decimal) -> str:
        return str(v)


class CustomerDetailOut(BaseModel):
    id: str
    name: str
    phone: str
    email: Optional[str] = None
    address: Optional[str] = None
    customer_group: str
    loyalty_points: int
    total_spent: Decimal
    notes: Optional[str] = None
    is_guest: bool
    created_at: str
    updated_at: str

    model_config = {"from_attributes": True}

    @field_serializer("total_spent")
    def serialize_decimal(self, v: Decimal) -> str:
        return str(v)
