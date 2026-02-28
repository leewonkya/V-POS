"""
Units router — manage the unit-of-measure catalog.

GET    /api/v1/units          list all active units
POST   /api/v1/units          create a unit        (units:write)
PATCH  /api/v1/units/{id}     update a unit        (units:write)
DELETE /api/v1/units/{id}     soft-delete a unit   (units:write)
"""

import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import require_permission
from app.models.user import User
from app.schemas.unit import UnitCreate, UnitUpdate
from app.services.unit_service import UnitService
from app.utils.responses import success_response

router = APIRouter(prefix="/units", tags=["Units"])


@router.get("", status_code=status.HTTP_200_OK)
async def list_units(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("units:read")),
):
    """List all active units (non-paginated — small catalog)."""
    svc = UnitService(db)
    return await svc.list()


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_unit(
    body: UnitCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("units:write")),
):
    """Create a new unit. Name is automatically uppercased."""
    svc = UnitService(db)
    return await svc.create(body)


@router.patch("/{id}", status_code=status.HTTP_200_OK)
async def update_unit(
    id: uuid.UUID,
    body: UnitUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("units:write")),
):
    """Partially update a unit."""
    svc = UnitService(db)
    return await svc.update(id, body)


@router.delete("/{id}", status_code=status.HTTP_200_OK)
async def delete_unit(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("units:write")),
):
    """Soft-delete a unit."""
    svc = UnitService(db)
    await svc.soft_delete(id)
    return success_response(None, "Unit deleted")
