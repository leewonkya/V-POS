"""
VariantRepository — CRUD for product variants.
"""

import uuid
from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.variant import ProductVariant
from app.repositories.base import BaseRepository


class VariantRepository(BaseRepository[ProductVariant]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(ProductVariant, db)

    async def get_by_product(self, product_id: uuid.UUID) -> Sequence[ProductVariant]:
        """Return all non-deleted variants for a given product, ordered by name."""
        result = await self.db.execute(
            select(ProductVariant)
            .where(
                ProductVariant.product_id == product_id,
                ProductVariant.is_deleted.is_(False),
            )
            .order_by(ProductVariant.name)
        )
        return result.scalars().all()

    async def sku_exists(
        self,
        sku: str,
        exclude_id: Optional[uuid.UUID] = None,
    ) -> bool:
        """Check whether a variant SKU is already taken (in products or variants tables)."""
        q = select(ProductVariant).where(
            ProductVariant.sku == sku,
            ProductVariant.is_deleted.is_(False),
        )
        if exclude_id:
            q = q.where(ProductVariant.id != exclude_id)
        result = await self.db.execute(q)
        return result.scalar_one_or_none() is not None
