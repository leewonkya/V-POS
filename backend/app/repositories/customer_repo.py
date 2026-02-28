import uuid
from decimal import Decimal
from datetime import datetime, timezone
from typing import Optional, Sequence, Tuple

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.customer import Customer
from app.repositories.base import BaseRepository


# ── Business constants (used by service + receipt module) ─────────────────────
LOYALTY_POINTS_PER_VND: int = 10_000       # 1 point per 10,000 VND
VIP_THRESHOLD_VND: Decimal = Decimal("5000000")  # 5,000,000 VND → VIP


class CustomerRepository(BaseRepository[Customer]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Customer, db)

    # ── Lookups ───────────────────────────────────────────────────────────────

    async def get_by_phone(self, phone: str) -> Optional[Customer]:
        result = await self.db.execute(
            select(Customer).where(
                Customer.phone == phone,
                Customer.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def get_guest(self) -> Optional[Customer]:
        """Return the default walk-in Guest customer record."""
        result = await self.db.execute(
            select(Customer).where(
                Customer.is_guest.is_(True),
                Customer.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    # ── Paginated search ──────────────────────────────────────────────────────

    async def search(
        self,
        page: int = 1,
        page_size: int = 20,
        search: Optional[str] = None,
        customer_group: Optional[str] = None,
    ) -> Tuple[Sequence[Customer], int]:
        q = select(Customer).where(Customer.is_deleted.is_(False))

        if search:
            like = f"%{search}%"
            q = q.where(
                or_(
                    Customer.name.ilike(like),
                    Customer.phone.ilike(like),
                    Customer.email.ilike(like),
                )
            )
        if customer_group:
            q = q.where(Customer.customer_group == customer_group.upper())

        count_q = select(func.count()).select_from(q.subquery())
        total: int = (await self.db.scalar(count_q)) or 0

        q = q.order_by(Customer.name).offset((page - 1) * page_size).limit(page_size)
        result = await self.db.execute(q)
        return result.scalars().all(), total

    # ── Spending / loyalty (called by Receipt module) ─────────────────────────

    async def add_spending(
        self,
        customer_id: uuid.UUID,
        amount: Decimal,
        loyalty_points_delta: int,
    ) -> Optional[Customer]:
        """
        Atomically update total_spent and loyalty_points.
        Auto-upgrades to VIP if threshold crossed.
        Called by ReceiptService when a sale is completed.
        """
        customer = await self.get_by_id(customer_id)
        if not customer or customer.is_guest:
            return customer

        customer.total_spent = max(Decimal("0"), customer.total_spent + amount)
        customer.loyalty_points = max(0, customer.loyalty_points + loyalty_points_delta)
        customer.updated_at = datetime.now(timezone.utc)

        # VIP auto-upgrade
        if (
            customer.customer_group == "REGULAR"
            and customer.total_spent >= VIP_THRESHOLD_VND
        ):
            customer.customer_group = "VIP"

        await self.db.flush()
        return customer

    async def adjust_loyalty(
        self, customer_id: uuid.UUID, delta: int
    ) -> Optional[Customer]:
        """Manually add or deduct loyalty points (always clamps to >= 0)."""
        customer = await self.get_by_id(customer_id)
        if not customer:
            return None
        customer.loyalty_points = max(0, customer.loyalty_points + delta)
        customer.updated_at = datetime.now(timezone.utc)
        await self.db.flush()
        return customer
