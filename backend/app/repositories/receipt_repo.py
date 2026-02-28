"""
ReceiptRepository, ReceiptItemRepository, PaymentTransactionRepository.
"""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Optional, Sequence, Tuple

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.receipt import PaymentTransaction, Receipt, ReceiptItem
from app.repositories.base import BaseRepository


class ReceiptRepository(BaseRepository[Receipt]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Receipt, db)

    # ── Read ──────────────────────────────────────────────────────────────────

    async def get_with_detail(self, id: uuid.UUID) -> Optional[Receipt]:
        """Fetch receipt with items, payments, customer, and creator eager-loaded."""
        result = await self.db.execute(
            select(Receipt)
            .where(Receipt.id == id, Receipt.is_deleted.is_(False))
            .options(
                selectinload(Receipt.items),
                selectinload(Receipt.payments),
                selectinload(Receipt.customer),
                selectinload(Receipt.creator),
            )
        )
        return result.scalar_one_or_none()

    async def get_by_receipt_number(self, receipt_number: str) -> Optional[Receipt]:
        result = await self.db.execute(
            select(Receipt).where(
                Receipt.receipt_number == receipt_number,
                Receipt.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def list_receipts(
        self,
        page: int = 1,
        page_size: int = 20,
        customer_id: Optional[uuid.UUID] = None,
        payment_status: Optional[str] = None,
        payment_method: Optional[str] = None,
        date_from: Optional[datetime] = None,
        date_to: Optional[datetime] = None,
        search: Optional[str] = None,
    ) -> Tuple[Sequence[Receipt], int]:
        q = (
            select(Receipt)
            .where(Receipt.is_deleted.is_(False))
            .options(selectinload(Receipt.customer))
        )

        if customer_id:
            q = q.where(Receipt.customer_id == customer_id)
        if payment_status:
            q = q.where(Receipt.payment_status == payment_status.upper())
        if payment_method:
            q = q.where(Receipt.payment_method == payment_method.upper())
        if date_from:
            q = q.where(Receipt.created_at >= date_from)
        if date_to:
            q = q.where(Receipt.created_at <= date_to)
        if search:
            q = q.where(Receipt.receipt_number.ilike(f"%{search}%"))

        count_q = select(func.count()).select_from(q.subquery())
        total: int = (await self.db.scalar(count_q)) or 0

        q = (
            q.order_by(Receipt.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await self.db.execute(q)
        return result.scalars().all(), total

    # ── Daily summary ─────────────────────────────────────────────────────────

    async def daily_summary(self, date: Optional[datetime] = None) -> dict[str, Any]:
        """Aggregate sales stats for a given UTC date (default: today)."""
        target = (date or datetime.now(timezone.utc)).date()
        day_start = datetime(target.year, target.month, target.day, tzinfo=timezone.utc)
        day_end = day_start + timedelta(days=1)

        # PAID receipts for the day
        paid = await self.db.execute(
            select(
                func.count(Receipt.id).label("count"),
                func.coalesce(func.sum(Receipt.final_amount), 0).label("revenue"),
            ).where(
                Receipt.is_deleted.is_(False),
                Receipt.payment_status == "PAID",
                Receipt.created_at >= day_start,
                Receipt.created_at < day_end,
            )
        )
        paid_row = paid.one()

        refund_count: int = (
            await self.db.scalar(
                select(func.count(Receipt.id)).where(
                    Receipt.is_deleted.is_(False),
                    Receipt.payment_status == "REFUNDED",
                    Receipt.created_at >= day_start,
                    Receipt.created_at < day_end,
                )
            )
        ) or 0

        # Breakdown by payment method (PAID only)
        breakdown_rows = await self.db.execute(
            select(
                Receipt.payment_method,
                func.count(Receipt.id).label("count"),
                func.coalesce(func.sum(Receipt.final_amount), 0).label("total"),
            )
            .where(
                Receipt.is_deleted.is_(False),
                Receipt.payment_status == "PAID",
                Receipt.created_at >= day_start,
                Receipt.created_at < day_end,
            )
            .group_by(Receipt.payment_method)
        )

        total_count: int = paid_row.count or 0
        total_revenue = paid_row.revenue or 0
        avg = (total_revenue / total_count) if total_count > 0 else 0

        return {
            "date": target.isoformat(),
            "total_receipts": total_count,
            "total_revenue": str(total_revenue),
            "average_receipt_value": str(round(avg, 2)),
            "refund_count": refund_count,
            "payment_method_breakdown": [
                {
                    "payment_method": row.payment_method,
                    "count": row.count,
                    "total": str(row.total),
                }
                for row in breakdown_rows
            ],
        }

    # ── Receipt number generation ─────────────────────────────────────────────

    async def next_receipt_number(self) -> str:
        """
        Generate the next sequential receipt number for today: REC-YYYYMMDD-NNNN.
        Counts existing receipts for today and increments. Safe for single-server POS.
        Unique constraint on receipt_number handles any edge-case race.
        """
        today = datetime.now(timezone.utc).date()
        today_str = today.strftime("%Y%m%d")
        today_start = datetime(today.year, today.month, today.day, tzinfo=timezone.utc)

        count: int = (
            await self.db.scalar(
                select(func.count(Receipt.id)).where(Receipt.created_at >= today_start)
            )
        ) or 0

        return f"REC-{today_str}-{count + 1:04d}"


class ReceiptItemRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, data: dict) -> ReceiptItem:
        item = ReceiptItem(**data)
        self.db.add(item)
        await self.db.flush()
        return item

    async def get_by_receipt(self, receipt_id: uuid.UUID) -> Sequence[ReceiptItem]:
        result = await self.db.execute(
            select(ReceiptItem).where(ReceiptItem.receipt_id == receipt_id)
        )
        return result.scalars().all()


class PaymentTransactionRepository:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(self, data: dict) -> PaymentTransaction:
        tx = PaymentTransaction(**data)
        self.db.add(tx)
        await self.db.flush()
        return tx
