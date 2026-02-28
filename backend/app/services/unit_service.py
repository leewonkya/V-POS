"""
UnitService — CRUD for the unit-of-measure catalog.
"""

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.unit_repo import UnitRepository
from app.schemas.unit import UnitCreate, UnitUpdate
from app.utils.exceptions import ConflictException, NotFoundException
from app.utils.responses import success_response


def _serialize(unit: Any) -> dict[str, Any]:
    return {
        "id": str(unit.id),
        "name": unit.name,
        "description": unit.description,
        "is_active": unit.is_active,
        "created_at": unit.created_at.isoformat(),
        "updated_at": unit.updated_at.isoformat(),
    }


class UnitService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = UnitRepository(db)

    async def list(self) -> dict[str, Any]:
        units = await self.repo.list_active()
        return success_response([_serialize(u) for u in units], "Units retrieved")

    async def create(self, data: UnitCreate) -> dict[str, Any]:
        name_upper = data.name.strip().upper()
        if await self.repo.get_by_name(name_upper):
            raise ConflictException(f"Unit '{name_upper}' already exists")
        unit = await self.repo.create({
            "name": name_upper,
            "description": data.description,
            "is_active": data.is_active,
        })
        return success_response(_serialize(unit), "Unit created", status_code=201)

    async def update(self, id: uuid.UUID, data: UnitUpdate) -> dict[str, Any]:
        unit = await self.repo.get_by_id(id)
        if not unit:
            raise NotFoundException("Unit not found")
        updates: dict[str, Any] = {}
        if data.name is not None:
            name_upper = data.name.strip().upper()
            existing = await self.repo.get_by_name(name_upper)
            if existing and existing.id != id:
                raise ConflictException(f"Unit '{name_upper}' already exists")
            updates["name"] = name_upper
        if data.description is not None:
            updates["description"] = data.description
        if data.is_active is not None:
            updates["is_active"] = data.is_active
        updated = await self.repo.update(id, updates)
        return success_response(_serialize(updated), "Unit updated")

    async def soft_delete(self, id: uuid.UUID) -> None:
        unit = await self.repo.get_by_id(id)
        if not unit:
            raise NotFoundException("Unit not found")
        await self.repo.soft_delete(id)
