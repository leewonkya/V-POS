import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_permission
from app.models.user import User
from app.schemas.inventory import StockAdjustRequest, StockTakeRequest, ThresholdUpdateRequest
from app.services.inventory_service import InventoryService
from app.utils.responses import success_response

router = APIRouter(prefix="/inventory", tags=["Inventory"])


@router.get("", status_code=status.HTTP_200_OK)
async def list_inventory(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: Optional[str] = Query(default=None, description="Filter by product name or SKU"),
    low_stock_only: bool = Query(default=False, description="Only show low-stock items"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("inventory:read")),
):
    """Paginated inventory list. Optionally filter to low-stock items."""
    svc = InventoryService(db)
    return await svc.list(
        page=page,
        page_size=page_size,
        low_stock_only=low_stock_only,
        search=search,
    )


@router.get("/low-stock", status_code=status.HTTP_200_OK)
async def list_low_stock(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("inventory:read")),
):
    """Shortcut: items at or below their low-stock threshold."""
    svc = InventoryService(db)
    return await svc.list(page=page, page_size=page_size, low_stock_only=True)


@router.get("/{product_id}", status_code=status.HTTP_200_OK)
async def get_inventory(
    product_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("inventory:read")),
):
    """Get current stock level for a single product."""
    svc = InventoryService(db)
    data = await svc.get_by_product(product_id)
    return success_response(data, "Inventory retrieved")


@router.get("/{product_id}/history", status_code=status.HTTP_200_OK)
async def get_adjustment_history(
    product_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("inventory:read")),
):
    """Paginated stock adjustment history for a product (newest first)."""
    svc = InventoryService(db)
    return await svc.get_history(product_id, page=page, page_size=page_size)


@router.patch("/{product_id}/threshold", status_code=status.HTTP_200_OK)
async def update_threshold(
    product_id: uuid.UUID,
    body: ThresholdUpdateRequest,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("inventory:write")),
):
    """Update the low-stock alert threshold for a product."""
    svc = InventoryService(db)
    data = await svc.update_threshold(product_id, body)
    return success_response(data, "Low-stock threshold updated")


@router.post("/adjust", status_code=status.HTTP_200_OK)
async def adjust_stock(
    body: StockAdjustRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("inventory:write")),
):
    """
    Manual stock adjustment.

    | adjustment_type | Effect |
    |-----------------|--------|
    | IN              | Add quantity (stock received) |
    | OUT             | Deduct quantity (loss/damage) |
    | ADJUSTMENT      | Add/set (manual correction) |
    | INITIAL         | First-time stock setup |
    """
    svc = InventoryService(db)
    data = await svc.adjust(body, actor_id=current_user.id)
    return success_response(data, "Stock adjusted")


@router.post("/stock-take", status_code=status.HTTP_200_OK)
async def stock_take(
    body: StockTakeRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("inventory:write")),
):
    """
    Bulk stock-take: set absolute quantities for multiple products at once.
    Creates an ADJUSTMENT audit record for each item whose quantity changed.
    """
    svc = InventoryService(db)
    return await svc.stock_take(body, actor_id=current_user.id)
