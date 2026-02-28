"""
InventoryRepository — stock read/write operations.
StockAdjustmentRepository — audit log (insert-only).
"""

import uuid
from datetime import datetime, timezone
from typing import Optional, Sequence, Tuple

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.inventory import Inventory, StockAdjustment
from app.models.product import Product
from app.repositories.base import BaseRepository


class InventoryRepository(BaseRepository[Inventory]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Inventory, db)

    # ── Lookups ───────────────────────────────────────────────────────────────

    async def get_by_product_id(
        self,
        product_id: uuid.UUID,
        variant_id: Optional[uuid.UUID] = None,
    ) -> Optional[Inventory]:
        """
        Fetch the inventory row for a product or a specific variant.

        - variant_id=None  → base product stock (variant_id IS NULL)
        - variant_id=<id>  → variant-specific stock row
        """
        if variant_id is not None:
            q = select(Inventory).where(
                Inventory.variant_id == variant_id,
                Inventory.is_deleted.is_(False),
            )
        else:
            q = select(Inventory).where(
                Inventory.product_id == product_id,
                Inventory.variant_id.is_(None),
                Inventory.is_deleted.is_(False),
            )
        result = await self.db.execute(
            q.options(selectinload(Inventory.product), selectinload(Inventory.variant))
        )
        return result.scalar_one_or_none()

    async def get_by_id_with_product(self, id: uuid.UUID) -> Optional[Inventory]:
        result = await self.db.execute(
            select(Inventory)
            .where(Inventory.id == id, Inventory.is_deleted.is_(False))
            .options(selectinload(Inventory.product), selectinload(Inventory.variant))
        )
        return result.scalar_one_or_none()

    # ── Paginated list ────────────────────────────────────────────────────────

    async def list_all(
        self,
        page: int = 1,
        page_size: int = 20,
        low_stock_only: bool = False,
        search: Optional[str] = None,
    ) -> Tuple[Sequence[Inventory], int]:
        """
        Paginated inventory list joined with Product for name/SKU.
        Optionally filter to low-stock rows only.
        """
        q = (
            select(Inventory)
            .join(Product, Inventory.product_id == Product.id)
            .where(
                Inventory.is_deleted.is_(False),
                Product.is_deleted.is_(False),
            )
            .options(selectinload(Inventory.product), selectinload(Inventory.variant))
        )

        if low_stock_only:
            # quantity <= low_stock_threshold
            q = q.where(Inventory.quantity <= Inventory.low_stock_threshold)

        if search:
            like = f"%{search}%"
            q = q.where(
                Product.name.ilike(like) | Product.sku.ilike(like)
            )

        count_q = select(func.count()).select_from(q.subquery())
        total: int = (await self.db.scalar(count_q)) or 0

        q = q.order_by(Product.name).offset((page - 1) * page_size).limit(page_size)
        result = await self.db.execute(q)
        return result.scalars().all(), total

    # ── Stock mutation ────────────────────────────────────────────────────────

    async def set_quantity(
        self, inventory: Inventory, new_qty: int
    ) -> Inventory:
        """Set quantity directly and update last_adjusted_at."""
        inventory.quantity = new_qty
        inventory.last_adjusted_at = datetime.now(timezone.utc)
        inventory.updated_at = datetime.now(timezone.utc)
        await self.db.flush()
        return inventory

    async def adjust_quantity(
        self, inventory: Inventory, delta: int
    ) -> Inventory:
        """Add delta to current quantity (delta can be negative for deductions)."""
        return await self.set_quantity(inventory, inventory.quantity + delta)


class StockAdjustmentRepository:
    """Insert-only repository for the immutable audit log."""

    def __init__(self, db: AsyncSession) -> None:
        self.db = db

    async def create(
        self,
        *,
        product_id: uuid.UUID,
        inventory_id: uuid.UUID,
        adjustment_type: str,
        quantity: int,
        quantity_before: int,
        quantity_after: int,
        created_by: uuid.UUID,
        variant_id: Optional[uuid.UUID] = None,
        reason: Optional[str] = None,
        reference_type: Optional[str] = None,
        reference_id: Optional[uuid.UUID] = None,
    ) -> StockAdjustment:
        record = StockAdjustment(
            product_id=product_id,
            variant_id=variant_id,
            inventory_id=inventory_id,
            adjustment_type=adjustment_type,
            quantity=quantity,
            quantity_before=quantity_before,
            quantity_after=quantity_after,
            reason=reason,
            reference_type=reference_type,
            reference_id=reference_id,
            created_by=created_by,
        )
        self.db.add(record)
        await self.db.flush()
        return record

    async def get_history(
        self,
        product_id: uuid.UUID,
        page: int = 1,
        page_size: int = 20,
    ) -> Tuple[Sequence[StockAdjustment], int]:
        """Paginated adjustment history for a single product (newest first)."""
        q = select(StockAdjustment).where(
            StockAdjustment.product_id == product_id
        )

        count_q = select(func.count()).select_from(q.subquery())
        total: int = (await self.db.scalar(count_q)) or 0

        q = (
            q.order_by(StockAdjustment.created_at.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        result = await self.db.execute(q)
        return result.scalars().all(), total
