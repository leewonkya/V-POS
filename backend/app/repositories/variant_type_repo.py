"""
VariantTypeRepository and VariantTypeValueRepository.
"""

import uuid
from typing import Optional, Sequence

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.variant_type import VariantType, VariantTypeValue
from app.repositories.base import BaseRepository


class VariantTypeRepository(BaseRepository[VariantType]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(VariantType, db)

    async def get_by_code(self, code: str) -> Optional[VariantType]:
        result = await self.db.execute(
            select(VariantType).where(
                VariantType.code == code,
                VariantType.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def list_active(self) -> Sequence[VariantType]:
        """Return all active types ordered by sort_order, with values eager-loaded."""
        result = await self.db.execute(
            select(VariantType)
            .where(VariantType.is_deleted.is_(False), VariantType.is_active.is_(True))
            .options(selectinload(VariantType.values))
            .order_by(VariantType.sort_order, VariantType.code)
        )
        return result.scalars().all()

    async def list_all(self) -> Sequence[VariantType]:
        """Return all types (including inactive), values eager-loaded."""
        result = await self.db.execute(
            select(VariantType)
            .where(VariantType.is_deleted.is_(False))
            .options(selectinload(VariantType.values))
            .order_by(VariantType.sort_order, VariantType.code)
        )
        return result.scalars().all()

    async def get_by_id_with_values(self, id: uuid.UUID) -> Optional[VariantType]:
        result = await self.db.execute(
            select(VariantType)
            .where(VariantType.id == id, VariantType.is_deleted.is_(False))
            .options(selectinload(VariantType.values))
        )
        return result.scalar_one_or_none()

    async def get_active_map(self) -> dict[str, VariantType]:
        """Return {code: VariantType} for all active types (with values loaded)."""
        types = await self.list_active()
        return {vt.code: vt for vt in types}


class VariantTypeValueRepository(BaseRepository[VariantTypeValue]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(VariantTypeValue, db)

    async def get_by_type(self, variant_type_id: uuid.UUID) -> Sequence[VariantTypeValue]:
        result = await self.db.execute(
            select(VariantTypeValue)
            .where(
                VariantTypeValue.variant_type_id == variant_type_id,
                VariantTypeValue.is_deleted.is_(False),
            )
            .order_by(VariantTypeValue.sort_order, VariantTypeValue.label)
        )
        return result.scalars().all()
