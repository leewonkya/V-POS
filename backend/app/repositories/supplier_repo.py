import uuid
from typing import Optional, Sequence, Tuple

from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.product import Product
from app.models.supplier import ProductSupplier, Supplier
from app.repositories.base import BaseRepository


class SupplierRepository(BaseRepository[Supplier]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Supplier, db)

    # ── Lookups ───────────────────────────────────────────────────────────────

    async def get_by_phone(self, phone: str) -> Optional[Supplier]:
        result = await self.db.execute(
            select(Supplier).where(
                Supplier.phone == phone,
                Supplier.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def get_by_tax_code(self, tax_code: str) -> Optional[Supplier]:
        result = await self.db.execute(
            select(Supplier).where(
                Supplier.tax_code == tax_code,
                Supplier.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def get_with_products(self, id: uuid.UUID) -> Optional[Supplier]:
        """Fetch supplier with all linked products eagerly loaded."""
        result = await self.db.execute(
            select(Supplier)
            .options(
                selectinload(Supplier.product_suppliers).selectinload(ProductSupplier.product)
            )
            .where(Supplier.id == id, Supplier.is_deleted.is_(False))
        )
        return result.scalar_one_or_none()

    # ── Paginated search ──────────────────────────────────────────────────────

    async def search(
        self,
        page: int = 1,
        page_size: int = 20,
        search: Optional[str] = None,
        is_active: Optional[bool] = None,
    ) -> Tuple[Sequence[Supplier], int]:
        q = select(Supplier).where(Supplier.is_deleted.is_(False))

        if search:
            like = f"%{search}%"
            q = q.where(
                or_(
                    Supplier.name.ilike(like),
                    Supplier.phone.ilike(like),
                    Supplier.contact_person.ilike(like),
                )
            )
        if is_active is not None:
            q = q.where(Supplier.is_active == is_active)

        count_q = select(func.count()).select_from(q.subquery())
        total: int = (await self.db.scalar(count_q)) or 0

        q = q.order_by(Supplier.name).offset((page - 1) * page_size).limit(page_size)
        result = await self.db.execute(q)
        return result.scalars().all(), total

    # ── Product-supplier link ─────────────────────────────────────────────────

    async def get_product_supplier_link(
        self, product_id: uuid.UUID, supplier_id: uuid.UUID
    ) -> Optional[ProductSupplier]:
        result = await self.db.execute(
            select(ProductSupplier).where(
                ProductSupplier.product_id == product_id,
                ProductSupplier.supplier_id == supplier_id,
            )
        )
        return result.scalar_one_or_none()

    async def get_product_suppliers(self, product_id: uuid.UUID) -> Sequence[ProductSupplier]:
        """All supplier links for a given product (with supplier eagerly loaded)."""
        result = await self.db.execute(
            select(ProductSupplier)
            .options(selectinload(ProductSupplier.supplier))
            .where(ProductSupplier.product_id == product_id)
        )
        return result.scalars().all()

    async def count_product_links(self, supplier_id: uuid.UUID) -> int:
        """Count active products linked to this supplier (for delete guard)."""
        count = await self.db.scalar(
            select(func.count()).select_from(
                select(ProductSupplier)
                .join(Product, Product.id == ProductSupplier.product_id)
                .where(
                    ProductSupplier.supplier_id == supplier_id,
                    Product.is_deleted.is_(False),
                )
                .subquery()
            )
        )
        return count or 0
