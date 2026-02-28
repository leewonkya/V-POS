import uuid
from typing import List, Optional, Sequence, Tuple

from sqlalchemy import or_, select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.product import Category, Product
from app.repositories.base import BaseRepository


class ProductRepository(BaseRepository[Product]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Product, db)

    # ── Lookups ───────────────────────────────────────────────────────────────

    async def get_by_sku(self, sku: str) -> Optional[Product]:
        result = await self.db.execute(
            select(Product).where(
                Product.sku == sku,
                Product.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def get_by_barcode(self, barcode: str) -> Optional[Product]:
        result = await self.db.execute(
            select(Product).where(
                Product.barcode == barcode,
                Product.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def get_by_id_with_category(self, id: uuid.UUID) -> Optional[Product]:
        """Fetch product with category eagerly loaded."""
        result = await self.db.execute(
            select(Product)
            .options(selectinload(Product.category))
            .where(Product.id == id, Product.is_deleted.is_(False))
        )
        return result.scalar_one_or_none()

    async def sku_exists(self, sku: str, exclude_id: Optional[uuid.UUID] = None) -> bool:
        q = select(func.count()).select_from(
            select(Product)
            .where(Product.sku == sku, Product.is_deleted.is_(False))
            .subquery()
        )
        if exclude_id:
            q = select(func.count()).select_from(
                select(Product)
                .where(
                    Product.sku == sku,
                    Product.is_deleted.is_(False),
                    Product.id != exclude_id,
                )
                .subquery()
            )
        return ((await self.db.scalar(q)) or 0) > 0

    async def barcode_exists(
        self, barcode: str, exclude_id: Optional[uuid.UUID] = None
    ) -> bool:
        q = select(Product).where(
            Product.barcode == barcode, Product.is_deleted.is_(False)
        )
        if exclude_id:
            q = q.where(Product.id != exclude_id)
        result = await self.db.execute(select(func.count()).select_from(q.subquery()))
        return ((result.scalar()) or 0) > 0

    # ── Paginated search ──────────────────────────────────────────────────────

    async def search(
        self,
        page: int = 1,
        page_size: int = 20,
        search: Optional[str] = None,
        category_id: Optional[uuid.UUID] = None,
        is_active: Optional[bool] = None,
    ) -> Tuple[Sequence[Product], int]:
        """Paginated product list with optional search and filters."""
        q = (
            select(Product)
            .options(selectinload(Product.category))
            .where(Product.is_deleted.is_(False))
        )

        if search:
            like = f"%{search}%"
            q = q.where(
                or_(
                    Product.name.ilike(like),
                    Product.sku.ilike(like),
                    Product.barcode.ilike(like),
                )
            )
        if category_id:
            q = q.where(Product.category_id == category_id)
        if is_active is not None:
            q = q.where(Product.is_active == is_active)

        count_q = select(func.count()).select_from(q.subquery())
        total: int = (await self.db.scalar(count_q)) or 0

        q = q.order_by(Product.created_at.desc()).offset((page - 1) * page_size).limit(page_size)
        result = await self.db.execute(q)
        return result.scalars().all(), total

    async def get_all_for_export(
        self,
        search: Optional[str] = None,
        category_id: Optional[uuid.UUID] = None,
    ) -> List[Product]:
        """Return all matching products (no pagination) for CSV export."""
        q = (
            select(Product)
            .options(selectinload(Product.category))
            .where(Product.is_deleted.is_(False))
        )
        if search:
            like = f"%{search}%"
            q = q.where(
                or_(
                    Product.name.ilike(like),
                    Product.sku.ilike(like),
                    Product.barcode.ilike(like),
                )
            )
        if category_id:
            q = q.where(Product.category_id == category_id)
        q = q.order_by(Product.name)
        result = await self.db.execute(q)
        return list(result.scalars().all())
