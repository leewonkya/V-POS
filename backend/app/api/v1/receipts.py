import uuid
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_permission
from app.models.user import User
from app.schemas.receipt import CreateSaleRequest, RefundRequest
from app.services.receipt_service import ReceiptService
from app.utils.responses import success_response

router = APIRouter(prefix="/receipts", tags=["Receipts"])


@router.get("/daily-summary", status_code=status.HTTP_200_OK)
async def daily_summary(
    date: Optional[datetime] = Query(
        default=None,
        description="UTC date to summarise (ISO 8601). Defaults to today.",
    ),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("receipts:read")),
):
    """
    Sales summary for a single day.

    Returns total revenue, receipt count, average receipt value,
    refund count, and a breakdown by payment method.
    """
    svc = ReceiptService(db)
    data = await svc.daily_summary(date)
    return success_response(data, "Daily summary retrieved")


@router.get("/export", status_code=status.HTTP_200_OK)
async def export_receipts(
    customer_id: Optional[uuid.UUID] = Query(default=None),
    payment_status: Optional[str] = Query(default=None, description="PENDING | PAID | REFUNDED"),
    payment_method: Optional[str] = Query(default=None, description="CASH | CARD | TRANSFER | MIXED"),
    date_from: Optional[datetime] = Query(default=None, description="Filter from this UTC datetime"),
    date_to: Optional[datetime] = Query(default=None, description="Filter up to this UTC datetime"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("receipts:read")),
):
    """Export filtered receipts as a CSV file."""
    svc = ReceiptService(db)
    csv_content = await svc.export_csv(
        customer_id=customer_id,
        payment_status=payment_status,
        payment_method=payment_method,
        date_from=date_from,
        date_to=date_to,
    )
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=receipts.csv"},
    )


@router.get("", status_code=status.HTTP_200_OK)
async def list_receipts(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: Optional[str] = Query(default=None, description="Search by receipt number"),
    customer_id: Optional[uuid.UUID] = Query(default=None),
    payment_status: Optional[str] = Query(default=None, description="PENDING | PAID | REFUNDED"),
    payment_method: Optional[str] = Query(default=None, description="CASH | CARD | TRANSFER | MIXED"),
    date_from: Optional[datetime] = Query(default=None, description="Filter from this UTC datetime"),
    date_to: Optional[datetime] = Query(default=None, description="Filter up to this UTC datetime"),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("receipts:read")),
):
    """Paginated receipt list with optional filters."""
    svc = ReceiptService(db)
    return await svc.list(
        page=page,
        page_size=page_size,
        customer_id=customer_id,
        payment_status=payment_status,
        payment_method=payment_method,
        search=search,
        date_from=date_from,
        date_to=date_to,
    )


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_sale(
    body: CreateSaleRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("receipts:write")),
):
    """
    Create a new POS sale (atomic).

    Steps executed in a single DB transaction:
    - Validate products and stock
    - Deduct inventory (creates SALE stock adjustments)
    - Create receipt + line items
    - Record payment transaction(s)
    - Update customer total_spent and loyalty points
    """
    svc = ReceiptService(db)
    data = await svc.create_sale(body, actor_id=current_user.id)
    return success_response(data, "Sale completed", status_code=201)


@router.get("/{id}", status_code=status.HTTP_200_OK)
async def get_receipt(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("receipts:read")),
):
    """Get receipt detail with line items and payment transactions."""
    svc = ReceiptService(db)
    data = await svc.get_by_id(id)
    return success_response(data, "Receipt retrieved")


@router.get("/{id}/print", status_code=status.HTTP_200_OK)
async def print_receipt(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("receipts:read")),
):
    """
    Print-ready receipt data.
    Returns the same detail payload with print_ready=true.
    The frontend/thermal printer renders this into a formatted receipt.
    """
    svc = ReceiptService(db)
    data = await svc.get_print_data(id)
    return success_response(data, "Print data ready")


@router.post("/{id}/refund", status_code=status.HTTP_200_OK)
async def refund_receipt(
    id: uuid.UUID,
    body: RefundRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(require_permission("receipts:refund")),
):
    """
    Process a full refund for a PAID receipt.

    - Restores stock for all line items (SALE_REFUND adjustments)
    - Sets receipt status to REFUNDED
    - Reverses customer spending and loyalty points
    - Records a REFUND payment transaction
    """
    svc = ReceiptService(db)
    data = await svc.refund(id, body, actor_id=current_user.id)
    return success_response(data, "Refund processed")
