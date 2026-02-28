import uuid
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.product import Category
from app.repositories.base import BaseRepository


class CategoryRepository(BaseRepository[Category]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Category, db)

    async def get_all_with_children(self) -> List[Category]:
        """Return all non-deleted categories with their immediate children eagerly loaded."""
        result = await self.db.execute(
            select(Category)
            .options(selectinload(Category.children))
            .where(Category.is_deleted.is_(False))
            .order_by(Category.name)
        )
        return list(result.scalars().all())

    async def get_roots(self) -> List[Category]:
        """Return top-level categories (parent_id IS NULL) with children pre-loaded."""
        result = await self.db.execute(
            select(Category)
            .options(selectinload(Category.children))
            .where(
                Category.parent_id.is_(None),
                Category.is_deleted.is_(False),
            )
            .order_by(Category.name)
        )
        return list(result.scalars().all())

    async def get_by_name(self, name: str) -> Optional[Category]:
        result = await self.db.execute(
            select(Category).where(
                Category.name == name,
                Category.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def get_with_children(self, id: uuid.UUID) -> Optional[Category]:
        result = await self.db.execute(
            select(Category)
            .options(selectinload(Category.children))
            .where(Category.id == id, Category.is_deleted.is_(False))
        )
        return result.scalar_one_or_none()
