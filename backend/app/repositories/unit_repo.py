"""
UnitRepository — CRUD for the unit catalog.
"""

from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.unit import Unit
from app.repositories.base import BaseRepository


class UnitRepository(BaseRepository[Unit]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Unit, db)

    async def get_by_name(self, name: str) -> Optional[Unit]:
        result = await self.db.execute(
            select(Unit).where(Unit.name == name, Unit.is_deleted.is_(False))
        )
        return result.scalar_one_or_none()

    async def list_active(self) -> Sequence[Unit]:
        """Return all active (non-deleted) units ordered by name."""
        result = await self.db.execute(
            select(Unit)
            .where(Unit.is_deleted.is_(False), Unit.is_active.is_(True))
            .order_by(Unit.name)
        )
        return result.scalars().all()
