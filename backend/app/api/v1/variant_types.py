"""
Variant Types router — manage the variant dimension schema.

GET    /api/v1/variant-types              list all types (with values)
POST   /api/v1/variant-types              create type                [products:write]
PATCH  /api/v1/variant-types/{id}         update type                [products:write]
DELETE /api/v1/variant-types/{id}         soft-delete type           [products:write]

GET    /api/v1/variant-types/{id}/values              list values for a type
POST   /api/v1/variant-types/{id}/values              add value      [products:write]
PATCH  /api/v1/variant-types/{id}/values/{value_id}   update value   [products:write]
DELETE /api/v1/variant-types/{id}/values/{value_id}   soft-delete    [products:write]
"""

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import require_permission
from app.models.user import User
from app.schemas.variant_type import (
    VariantTypeCreate,
    VariantTypeUpdate,
    VariantTypeValueCreate,
    VariantTypeValueUpdate,
)
from app.services.variant_type_service import VariantTypeService
from app.utils.responses import success_response

router = APIRouter(prefix="/variant-types", tags=["Variant Types"])


# ── Variant Types ──────────────────────────────────────────────────────────────

@router.get("", status_code=status.HTTP_200_OK)
async def list_variant_types(
    active_only: bool = Query(default=False, description="Only return active types"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("products:read")),
):
    """List all variant dimension types with their predefined values."""
    svc = VariantTypeService(db)
    return await svc.list(active_only=active_only)


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_variant_type(
    body: VariantTypeCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("products:write")),
):
    """Create a new variant dimension type. Code is automatically uppercased."""
    svc = VariantTypeService(db)
    return await svc.create(body)


@router.patch("/{id}", status_code=status.HTTP_200_OK)
async def update_variant_type(
    id: uuid.UUID,
    body: VariantTypeUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("products:write")),
):
    """Partially update a variant type."""
    svc = VariantTypeService(db)
    return await svc.update(id, body)


@router.delete("/{id}", status_code=status.HTTP_200_OK)
async def delete_variant_type(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("products:write")),
):
    """Soft-delete a variant type."""
    svc = VariantTypeService(db)
    await svc.soft_delete(id)
    return success_response(None, "Variant type deleted")


# ── Variant Type Values ────────────────────────────────────────────────────────

@router.get("/{id}/values", status_code=status.HTTP_200_OK)
async def list_variant_type_values(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("products:read")),
):
    """List all predefined values for a variant type."""
    svc = VariantTypeService(db)
    return await svc.list_values(id)


@router.post("/{id}/values", status_code=status.HTTP_201_CREATED)
async def create_variant_type_value(
    id: uuid.UUID,
    body: VariantTypeValueCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("products:write")),
):
    """Add a predefined value to a variant type."""
    svc = VariantTypeService(db)
    return await svc.create_value(id, body)


@router.patch("/{id}/values/{value_id}", status_code=status.HTTP_200_OK)
async def update_variant_type_value(
    id: uuid.UUID,
    value_id: uuid.UUID,
    body: VariantTypeValueUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("products:write")),
):
    """Update a predefined value."""
    svc = VariantTypeService(db)
    return await svc.update_value(id, value_id, body)


@router.delete("/{id}/values/{value_id}", status_code=status.HTTP_200_OK)
async def delete_variant_type_value(
    id: uuid.UUID,
    value_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("products:write")),
):
    """Soft-delete a predefined value."""
    svc = VariantTypeService(db)
    await svc.delete_value(id, value_id)
    return success_response(None, "Value deleted")
