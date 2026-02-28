"""
VariantService — product variant management with inventory wiring.

On create: auto-generates SKU if needed, creates ProductVariant row,
           then auto-creates an Inventory row (qty=0) via InventoryService.
"""

import random
import string
import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.variant import ProductVariant
from app.repositories.product_repo import ProductRepository
from app.repositories.variant_repo import VariantRepository
from app.repositories.variant_type_repo import VariantTypeRepository
from app.schemas.variant import VariantCreate, VariantUpdate
from app.services.inventory_service import InventoryService
from app.utils.exceptions import BadRequestException, ConflictException, NotFoundException
from app.utils.responses import success_response


def _generate_variant_sku(parent_sku: str) -> str:
    """Generate a variant SKU: {parent_sku}-{4 random alphanum chars}."""
    chars = string.ascii_uppercase + string.digits
    return f"{parent_sku}-{''.join(random.choices(chars, k=4))}"


def _serialize(v: ProductVariant) -> dict[str, Any]:
    return {
        "id": str(v.id),
        "product_id": str(v.product_id),
        "name": v.name,
        "sku": v.sku,
        "barcode": v.barcode,
        "attributes": v.attributes,
        "cost_price": str(v.cost_price) if v.cost_price is not None else None,
        "selling_price": str(v.selling_price) if v.selling_price is not None else None,
        "unit": v.unit,
        "is_active": v.is_active,
        "created_at": v.created_at.isoformat(),
        "updated_at": v.updated_at.isoformat(),
    }


async def _validate_attributes(attributes: dict, type_repo: VariantTypeRepository) -> None:
    """
    Validate that each key in `attributes` matches an active VariantType.code,
    and that select-type values exist in the allowed set.
    Raises BadRequestException on the first violation.
    """
    if not attributes:
        return
    type_map = await type_repo.get_active_map()
    for key, value in attributes.items():
        vt = type_map.get(key.upper())
        if not vt:
            raise BadRequestException(
                f"Unknown variant attribute key '{key}'. "
                f"Active types: {', '.join(sorted(type_map.keys()))}"
            )
        if vt.input_type == "select":
            allowed = {v.value for v in (vt.values or []) if not v.is_deleted and v.is_active}
            if str(value) not in allowed:
                raise BadRequestException(
                    f"Invalid value '{value}' for attribute '{key}'. "
                    f"Allowed: {', '.join(sorted(allowed))}"
                )


class VariantService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = VariantRepository(db)
        self.prod_repo = ProductRepository(db)
        self.type_repo = VariantTypeRepository(db)

    async def list_for_product(self, product_id: uuid.UUID) -> dict[str, Any]:
        product = await self.prod_repo.get_by_id(product_id)
        if not product:
            raise NotFoundException("Product not found")
        variants = await self.repo.get_by_product(product_id)
        return success_response([_serialize(v) for v in variants], "Variants retrieved")

    async def create(self, product_id: uuid.UUID, data: VariantCreate) -> dict[str, Any]:
        product = await self.prod_repo.get_by_id(product_id)
        if not product:
            raise NotFoundException("Product not found")

        # Resolve SKU — use provided or auto-generate
        if data.sku:
            sku = data.sku.strip().upper()
            if await self.repo.sku_exists(sku):
                raise ConflictException(f"Variant SKU '{sku}' already exists")
        else:
            sku = None
            for _ in range(10):
                candidate = _generate_variant_sku(product.sku)
                if not await self.repo.sku_exists(candidate):
                    sku = candidate
                    break
            if not sku:
                raise ConflictException("Could not generate a unique variant SKU — try again")

        # Validate attributes against active variant types (if provided)
        if data.attributes:
            await _validate_attributes(data.attributes, self.type_repo)

        variant = await self.repo.create({
            "product_id": product_id,
            "name": data.name,
            "sku": sku,
            "barcode": data.barcode,
            "attributes": data.attributes,
            "cost_price": data.cost_price,
            "selling_price": data.selling_price,
            "unit": data.unit,
            "is_active": data.is_active,
        })

        # Auto-create inventory row (quantity=0) for this variant
        await InventoryService.ensure_inventory(product_id, self.db, variant_id=variant.id)

        return success_response(_serialize(variant), "Variant created", status_code=201)

    async def update(
        self,
        product_id: uuid.UUID,
        variant_id: uuid.UUID,
        data: VariantUpdate,
    ) -> dict[str, Any]:
        variant = await self.repo.get_by_id(variant_id)
        if not variant or variant.product_id != product_id:
            raise NotFoundException("Variant not found")

        updates: dict[str, Any] = {}
        if data.name is not None:
            updates["name"] = data.name
        if data.sku is not None:
            sku = data.sku.strip().upper()
            if await self.repo.sku_exists(sku, exclude_id=variant_id):
                raise ConflictException(f"Variant SKU '{sku}' already exists")
            updates["sku"] = sku
        if data.barcode is not None:
            updates["barcode"] = data.barcode
        if data.attributes is not None:
            await _validate_attributes(data.attributes, self.type_repo)
            updates["attributes"] = data.attributes
        if data.cost_price is not None:
            updates["cost_price"] = data.cost_price
        if data.selling_price is not None:
            updates["selling_price"] = data.selling_price
        if data.unit is not None:
            updates["unit"] = data.unit
        if data.is_active is not None:
            updates["is_active"] = data.is_active

        updated = await self.repo.update(variant_id, updates)
        return success_response(_serialize(updated), "Variant updated")

    async def soft_delete(self, product_id: uuid.UUID, variant_id: uuid.UUID) -> None:
        variant = await self.repo.get_by_id(variant_id)
        if not variant or variant.product_id != product_id:
            raise NotFoundException("Variant not found")
        await self.repo.soft_delete(variant_id)
