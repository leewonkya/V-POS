"""
Unit catalog Pydantic schemas.
"""

from datetime import datetime
from typing import Optional
from uuid import UUID

from pydantic import BaseModel, Field


class UnitCreate(BaseModel):
    name: str = Field(..., max_length=30, description="Unit name (will be uppercased)")
    description: Optional[str] = Field(default=None, max_length=255)
    is_active: bool = True


class UnitUpdate(BaseModel):
    name: Optional[str] = Field(default=None, max_length=30)
    description: Optional[str] = Field(default=None, max_length=255)
    is_active: Optional[bool] = None


class UnitOut(BaseModel):
    id: UUID
    name: str
    description: Optional[str]
    is_active: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
