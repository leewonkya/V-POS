"""
Generic async repository with common CRUD operations.

Subclass this for every domain model:

    class ProductRepository(BaseRepository[Product]):
        def __init__(self, db: AsyncSession) -> None:
            super().__init__(Product, db)
"""

import uuid
from datetime import datetime, timezone
from typing import Any, Generic, List, Optional, Sequence, Tuple, Type, TypeVar

from sqlalchemy import desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.base import BaseModel

ModelType = TypeVar("ModelType", bound=BaseModel)


class BaseRepository(Generic[ModelType]):
    def __init__(self, model: Type[ModelType], db: AsyncSession) -> None:
        self.model = model
        self.db = db

    # ── Read ──────────────────────────────────────────────────────────────────

    async def get_by_id(self, id: uuid.UUID) -> Optional[ModelType]:
        """Fetch a single record by primary key (excludes soft-deleted)."""
        result = await self.db.execute(
            select(self.model).where(
                self.model.id == id,
                self.model.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def get_all(
        self,
        page: int = 1,
        page_size: int = 20,
        filters: Optional[List[Any]] = None,
        order_by: Optional[Any] = None,
        options: Optional[List[Any]] = None,
    ) -> Tuple[Sequence[ModelType], int]:
        """
        Paginated list with optional filters and eager-loading options.

        Returns (records, total_count).
        """
        base_q = select(self.model).where(self.model.is_deleted.is_(False))

        if filters:
            for f in filters:
                base_q = base_q.where(f)

        # Total count (before pagination)
        count_q = select(func.count()).select_from(base_q.subquery())
        total: int = (await self.db.scalar(count_q)) or 0

        # Eager loading
        if options:
            for opt in options:
                base_q = base_q.options(opt)

        # Ordering
        base_q = base_q.order_by(order_by if order_by is not None else desc(self.model.created_at))

        # Pagination
        base_q = base_q.offset((page - 1) * page_size).limit(page_size)

        result = await self.db.execute(base_q)
        return result.scalars().all(), total

    async def exists(self, **kwargs: Any) -> bool:
        """Check whether a non-deleted record matching kwargs exists."""
        conditions = [
            getattr(self.model, k) == v
            for k, v in kwargs.items()
            if hasattr(self.model, k)
        ]
        conditions.append(self.model.is_deleted.is_(False))
        count = await self.db.scalar(
            select(func.count()).select_from(
                select(self.model).where(*conditions).subquery()
            )
        )
        return (count or 0) > 0

    # ── Write ─────────────────────────────────────────────────────────────────

    async def create(self, data: dict) -> ModelType:
        """Insert a new record and return it (flushed but not committed)."""
        db_obj = self.model(**data)
        self.db.add(db_obj)
        await self.db.flush()
        await self.db.refresh(db_obj)
        return db_obj

    async def update(self, id: uuid.UUID, data: dict) -> Optional[ModelType]:
        """Update fields on an existing record; sets updated_at automatically."""
        db_obj = await self.get_by_id(id)
        if db_obj is None:
            return None
        for key, value in data.items():
            if hasattr(db_obj, key):
                setattr(db_obj, key, value)
        db_obj.updated_at = datetime.now(timezone.utc)
        await self.db.flush()
        await self.db.refresh(db_obj)
        return db_obj

    async def soft_delete(self, id: uuid.UUID) -> bool:
        """Mark record as deleted; returns False if not found."""
        db_obj = await self.get_by_id(id)
        if db_obj is None:
            return False
        db_obj.is_deleted = True
        db_obj.deleted_at = datetime.now(timezone.utc)
        db_obj.updated_at = datetime.now(timezone.utc)
        await self.db.flush()
        return True
