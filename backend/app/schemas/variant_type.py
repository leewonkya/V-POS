"""
VariantType and VariantTypeValue Pydantic schemas.
"""

from datetime import datetime
from typing import List, Literal, Optional
from uuid import UUID

from pydantic import BaseModel, Field, field_validator

VALID_INPUT_TYPES = {"select", "text", "number"}


# ── VariantTypeValue ───────────────────────────────────────────────────────────

class VariantTypeValueCreate(BaseModel):
    code: Optional[str] = Field(default=None, max_length=50)
    label: str = Field(..., max_length=100)
    value: str = Field(..., max_length=100)
    sort_order: int = Field(default=0, ge=0)
    is_active: bool = True


class VariantTypeValueUpdate(BaseModel):
    code: Optional[str] = Field(default=None, max_length=50)
    label: Optional[str] = Field(default=None, max_length=100)
    value: Optional[str] = Field(default=None, max_length=100)
    sort_order: Optional[int] = Field(default=None, ge=0)
    is_active: Optional[bool] = None


class VariantTypeValueOut(BaseModel):
    id: UUID
    variant_type_id: UUID
    code: Optional[str]
    label: str
    value: str
    sort_order: int
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ── VariantType ────────────────────────────────────────────────────────────────

class VariantTypeCreate(BaseModel):
    code: str = Field(..., max_length=50, description="Uppercase code, e.g. 'SIZE'")
    name: str = Field(..., max_length=100, description="Display name, e.g. 'Size'")
    input_type: str = Field(default="text", description="select | text | number")
    is_active: bool = True
    sort_order: int = Field(default=0, ge=0)

    @field_validator("code")
    @classmethod
    def uppercase_code(cls, v: str) -> str:
        return v.strip().upper()

    @field_validator("input_type")
    @classmethod
    def validate_input_type(cls, v: str) -> str:
        if v not in VALID_INPUT_TYPES:
            raise ValueError(f"input_type must be one of: {', '.join(sorted(VALID_INPUT_TYPES))}")
        return v


class VariantTypeUpdate(BaseModel):
    code: Optional[str] = Field(default=None, max_length=50)
    name: Optional[str] = Field(default=None, max_length=100)
    input_type: Optional[str] = Field(default=None)
    is_active: Optional[bool] = None
    sort_order: Optional[int] = Field(default=None, ge=0)

    @field_validator("code")
    @classmethod
    def uppercase_code(cls, v: Optional[str]) -> Optional[str]:
        return v.strip().upper() if v else v

    @field_validator("input_type")
    @classmethod
    def validate_input_type(cls, v: Optional[str]) -> Optional[str]:
        if v is not None and v not in VALID_INPUT_TYPES:
            raise ValueError(f"input_type must be one of: {', '.join(sorted(VALID_INPUT_TYPES))}")
        return v


class VariantTypeOut(BaseModel):
    id: UUID
    code: str
    name: str
    input_type: str
    is_active: bool
    sort_order: int
    values: List[VariantTypeValueOut] = []
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}


# ── Variant schema (returned by GET /products/{id}?include=variant_schema) ────

class VariantSchemaEntry(BaseModel):
    """One dimension in the variant builder schema."""

    code: str
    name: str
    input_type: str
    values: List[str] = Field(
        default=[],
        description="Allowed values (only populated when input_type=select)",
    )
