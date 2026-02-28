"""
VariantTypeService — CRUD for variant dimension types and their predefined values.

The variant schema (list of active types + allowed values) is consumed by:
  - GET /products/{id}?include=variant_schema
  - VariantService.create/update (attribute validation)
"""

import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.variant_type import VariantType, VariantTypeValue
from app.repositories.variant_type_repo import VariantTypeRepository, VariantTypeValueRepository
from app.schemas.variant_type import (
    VariantTypeCreate,
    VariantTypeUpdate,
    VariantTypeValueCreate,
    VariantTypeValueUpdate,
)
from app.utils.exceptions import ConflictException, NotFoundException
from app.utils.responses import success_response


# ── Serializers ────────────────────────────────────────────────────────────────

def _serialize_value(v: VariantTypeValue) -> dict[str, Any]:
    return {
        "id": str(v.id),
        "variant_type_id": str(v.variant_type_id),
        "code": v.code,
        "label": v.label,
        "value": v.value,
        "sort_order": v.sort_order,
        "is_active": v.is_active,
        "created_at": v.created_at.isoformat(),
        "updated_at": v.updated_at.isoformat(),
    }


def _serialize_type(vt: VariantType) -> dict[str, Any]:
    # Only include active, non-deleted values in the output
    active_values = [
        v for v in (vt.values or [])
        if not v.is_deleted and v.is_active
    ]
    active_values.sort(key=lambda v: (v.sort_order, v.label))
    return {
        "id": str(vt.id),
        "code": vt.code,
        "name": vt.name,
        "input_type": vt.input_type,
        "is_active": vt.is_active,
        "sort_order": vt.sort_order,
        "values": [_serialize_value(v) for v in active_values],
        "created_at": vt.created_at.isoformat(),
        "updated_at": vt.updated_at.isoformat(),
    }


def build_variant_schema(types: list[VariantType]) -> list[dict[str, Any]]:
    """
    Convert a list of VariantType rows into the variant_schema shape consumed by FE:
    [{ code, name, input_type, values: [str, ...] }]
    """
    schema = []
    for vt in types:
        active_values = sorted(
            [v for v in (vt.values or []) if not v.is_deleted and v.is_active],
            key=lambda v: (v.sort_order, v.label),
        )
        schema.append({
            "code": vt.code,
            "name": vt.name,
            "input_type": vt.input_type,
            "values": [v.value for v in active_values] if vt.input_type == "select" else [],
        })
    return schema


# ── Service ────────────────────────────────────────────────────────────────────

class VariantTypeService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.type_repo = VariantTypeRepository(db)
        self.value_repo = VariantTypeValueRepository(db)

    # ── VariantType CRUD ──────────────────────────────────────────────────────

    async def list(self, active_only: bool = False) -> dict[str, Any]:
        types = await self.type_repo.list_active() if active_only else await self.type_repo.list_all()
        return success_response([_serialize_type(vt) for vt in types], "Variant types retrieved")

    async def create(self, data: VariantTypeCreate) -> dict[str, Any]:
        if await self.type_repo.get_by_code(data.code):
            raise ConflictException(f"Variant type '{data.code}' already exists")
        vt = await self.type_repo.create({
            "code": data.code,
            "name": data.name,
            "input_type": data.input_type,
            "is_active": data.is_active,
            "sort_order": data.sort_order,
        })
        vt = await self.type_repo.get_by_id_with_values(vt.id)
        return success_response(_serialize_type(vt), "Variant type created", status_code=201)

    async def update(self, id: uuid.UUID, data: VariantTypeUpdate) -> dict[str, Any]:
        vt = await self.type_repo.get_by_id(id)
        if not vt:
            raise NotFoundException("Variant type not found")
        updates: dict[str, Any] = {}
        if data.code is not None:
            existing = await self.type_repo.get_by_code(data.code)
            if existing and existing.id != id:
                raise ConflictException(f"Variant type code '{data.code}' already exists")
            updates["code"] = data.code
        if data.name is not None:
            updates["name"] = data.name
        if data.input_type is not None:
            updates["input_type"] = data.input_type
        if data.is_active is not None:
            updates["is_active"] = data.is_active
        if data.sort_order is not None:
            updates["sort_order"] = data.sort_order
        await self.type_repo.update(id, updates)
        updated = await self.type_repo.get_by_id_with_values(id)
        return success_response(_serialize_type(updated), "Variant type updated")

    async def soft_delete(self, id: uuid.UUID) -> None:
        vt = await self.type_repo.get_by_id(id)
        if not vt:
            raise NotFoundException("Variant type not found")
        await self.type_repo.soft_delete(id)

    # ── VariantTypeValue CRUD ─────────────────────────────────────────────────

    async def list_values(self, variant_type_id: uuid.UUID) -> dict[str, Any]:
        vt = await self.type_repo.get_by_id(variant_type_id)
        if not vt:
            raise NotFoundException("Variant type not found")
        values = await self.value_repo.get_by_type(variant_type_id)
        return success_response([_serialize_value(v) for v in values], "Values retrieved")

    async def create_value(
        self, variant_type_id: uuid.UUID, data: VariantTypeValueCreate
    ) -> dict[str, Any]:
        vt = await self.type_repo.get_by_id(variant_type_id)
        if not vt:
            raise NotFoundException("Variant type not found")
        value = await self.value_repo.create({
            "variant_type_id": variant_type_id,
            "code": data.code,
            "label": data.label,
            "value": data.value,
            "sort_order": data.sort_order,
            "is_active": data.is_active,
        })
        return success_response(_serialize_value(value), "Value created", status_code=201)

    async def update_value(
        self,
        variant_type_id: uuid.UUID,
        value_id: uuid.UUID,
        data: VariantTypeValueUpdate,
    ) -> dict[str, Any]:
        value = await self.value_repo.get_by_id(value_id)
        if not value or value.variant_type_id != variant_type_id:
            raise NotFoundException("Variant type value not found")
        updates: dict[str, Any] = {}
        if data.code is not None:
            updates["code"] = data.code
        if data.label is not None:
            updates["label"] = data.label
        if data.value is not None:
            updates["value"] = data.value
        if data.sort_order is not None:
            updates["sort_order"] = data.sort_order
        if data.is_active is not None:
            updates["is_active"] = data.is_active
        updated = await self.value_repo.update(value_id, updates)
        return success_response(_serialize_value(updated), "Value updated")

    async def delete_value(self, variant_type_id: uuid.UUID, value_id: uuid.UUID) -> None:
        value = await self.value_repo.get_by_id(value_id)
        if not value or value.variant_type_id != variant_type_id:
            raise NotFoundException("Variant type value not found")
        await self.value_repo.soft_delete(value_id)
