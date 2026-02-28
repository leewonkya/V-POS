import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import require_permission
from app.models.user import User
from app.schemas.customer import CustomerCreate, CustomerUpdate, LoyaltyAdjust
from app.services.customer_service import CustomerService
from app.utils.responses import success_response

router = APIRouter(prefix="/customers", tags=["Customers"])


@router.get("", status_code=status.HTTP_200_OK)
async def list_customers(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: Optional[str] = Query(default=None, description="Search by name, phone, or email"),
    customer_group: Optional[str] = Query(default=None, description="REGULAR | VIP | WHOLESALE"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("customers:read")),
):
    """Paginated customer list with optional search and group filter."""
    svc = CustomerService(db)
    return await svc.list(
        page=page, page_size=page_size,
        search=search, customer_group=customer_group,
    )


@router.get("/guest", status_code=status.HTTP_200_OK)
async def get_guest_customer(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("customers:read")),
):
    """Return the default walk-in Guest customer record (used for anonymous sales)."""
    svc = CustomerService(db)
    data = await svc.get_guest()
    return success_response(data, "Guest customer retrieved")


@router.get("/{id}", status_code=status.HTTP_200_OK)
async def get_customer(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("customers:read")),
):
    """Get customer detail."""
    svc = CustomerService(db)
    data = await svc.get_by_id(id)
    return success_response(data, "Customer retrieved")


@router.get("/{id}/receipts", status_code=status.HTTP_200_OK)
async def get_customer_receipts(
    id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("customers:read")),
):
    """
    Customer purchase history (paginated).
    Fully implemented once the Receipt module is added.
    """
    svc = CustomerService(db)
    return await svc.get_receipts(id, page=page, page_size=page_size)


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_customer(
    body: CustomerCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("customers:write")),
):
    """Create a new customer. Phone must be unique."""
    svc = CustomerService(db)
    data = await svc.create(body)
    return success_response(data, "Customer created", status_code=201)


@router.patch("/{id}", status_code=status.HTTP_200_OK)
async def update_customer(
    id: uuid.UUID,
    body: CustomerUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("customers:write")),
):
    """Partially update a customer."""
    svc = CustomerService(db)
    data = await svc.update(id, body)
    return success_response(data, "Customer updated")


@router.delete("/{id}", status_code=status.HTTP_200_OK)
async def delete_customer(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("customers:delete")),
):
    """Soft-delete a customer. The Guest record cannot be deleted."""
    svc = CustomerService(db)
    await svc.soft_delete(id)
    return success_response(None, "Customer deleted")


@router.patch("/{id}/loyalty", status_code=status.HTTP_200_OK)
async def adjust_loyalty(
    id: uuid.UUID,
    body: LoyaltyAdjust,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("customers:write")),
):
    """
    Manually adjust loyalty points.
    Use positive values to add, negative to deduct.
    Points are clamped to a minimum of 0.
    """
    svc = CustomerService(db)
    data = await svc.adjust_loyalty(id, body)
    return success_response(data, "Loyalty points adjusted")
