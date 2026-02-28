import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import require_permission
from app.models.user import User
from app.schemas.supplier import SupplierCreate, SupplierUpdate
from app.services.supplier_service import SupplierService
from app.utils.responses import success_response

router = APIRouter(prefix="/suppliers", tags=["Suppliers"])


@router.get("", status_code=status.HTTP_200_OK)
async def list_suppliers(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: Optional[str] = Query(default=None, description="Search by name, phone, or contact"),
    is_active: Optional[bool] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("suppliers:read")),
):
    """Paginated supplier list with optional search."""
    svc = SupplierService(db)
    return await svc.list(page=page, page_size=page_size, search=search, is_active=is_active)


@router.get("/{id}", status_code=status.HTTP_200_OK)
async def get_supplier(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("suppliers:read")),
):
    """Get supplier detail including linked products."""
    svc = SupplierService(db)
    data = await svc.get_by_id(id)
    return success_response(data, "Supplier retrieved")


@router.get("/{id}/products", status_code=status.HTTP_200_OK)
async def get_supplier_products(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("suppliers:read")),
):
    """List all products supplied by this supplier (with supply prices)."""
    svc = SupplierService(db)
    products = await svc.get_supplier_products(id)
    return success_response(products, "Supplier products retrieved")


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_supplier(
    body: SupplierCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("suppliers:write")),
):
    """Create a new supplier. Tax code must be unique if provided."""
    svc = SupplierService(db)
    data = await svc.create(body)
    return success_response(data, "Supplier created", status_code=201)


@router.patch("/{id}", status_code=status.HTTP_200_OK)
async def update_supplier(
    id: uuid.UUID,
    body: SupplierUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("suppliers:write")),
):
    """Partially update a supplier."""
    svc = SupplierService(db)
    data = await svc.update(id, body)
    return success_response(data, "Supplier updated")


@router.delete("/{id}", status_code=status.HTTP_200_OK)
async def delete_supplier(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("suppliers:delete")),
):
    """
    Soft-delete a supplier.
    Will be blocked if supplier has active purchase orders (future module guard).
    """
    svc = SupplierService(db)
    await svc.soft_delete(id)
    return success_response(None, "Supplier deleted")
