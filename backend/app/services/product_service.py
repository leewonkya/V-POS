"""
ProductService — business logic for products.

SKU auto-generation: PRD-XXXXXX (6 random uppercase alphanumeric chars).
"""

import csv
import io
import logging
import random
import string
import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import Product
from app.repositories.category_repo import CategoryRepository
from app.repositories.product_repo import ProductRepository
from app.repositories.variant_repo import VariantRepository
from app.repositories.variant_type_repo import VariantTypeRepository
from app.schemas.product import ProductCreate, ProductUpdate
from app.services.variant_type_service import build_variant_schema
from app.utils.exceptions import ConflictException, NotFoundException
from app.utils.responses import paginated_response

# Imported lazily inside create() to avoid circular imports at module load time
# from app.services.inventory_service import InventoryService

logger = logging.getLogger(__name__)


def _generate_sku() -> str:
    """Generate a random SKU in the format PRD-XXXXXX."""
    chars = string.ascii_uppercase + string.digits
    return "PRD-" + "".join(random.choices(chars, k=6))


def _serialize(product: Product) -> dict[str, Any]:
    category_data = None
    if product.category:
        category_data = {
            "id": str(product.category.id),
            "name": product.category.name,
            "parent_id": str(product.category.parent_id) if product.category.parent_id else None,
        }
    return {
        "id": str(product.id),
        "name": product.name,
        "sku": product.sku,
        "barcode": product.barcode,
        "description": product.description,
        "category_id": str(product.category_id) if product.category_id else None,
        "category": category_data,
        "cost_price": str(product.cost_price),
        "selling_price": str(product.selling_price),
        "image_url": product.image_url,
        "unit": product.unit,
        "is_active": product.is_active,
        "created_at": product.created_at.isoformat(),
        "updated_at": product.updated_at.isoformat(),
    }


class ProductService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = ProductRepository(db)
        self.cat_repo = CategoryRepository(db)

    # ── List ──────────────────────────────────────────────────────────────────

    async def list(
        self,
        page: int = 1,
        page_size: int = 20,
        search: str | None = None,
        category_id: str | None = None,
        is_active: bool | None = None,
    ) -> dict[str, Any]:
        cat_uuid = uuid.UUID(category_id) if category_id else None
        products, total = await self.repo.search(
            page=page,
            page_size=page_size,
            search=search,
            category_id=cat_uuid,
            is_active=is_active,
        )
        return paginated_response(
            data=[_serialize(p) for p in products],
            total=total,
            page=page,
            page_size=page_size,
        )

    # ── Get by ID ─────────────────────────────────────────────────────────────

    async def get_by_id(
        self,
        id: uuid.UUID,
        include: set[str] | None = None,
    ) -> dict[str, Any]:
        """
        Fetch a single product.

        include can contain:
          "variants"       — append variants[] array
          "variant_schema" — append variant_schema[] (active types + allowed values)
        """
        product = await self.repo.get_by_id_with_category(id)
        if not product:
            raise NotFoundException("Product not found")
        data = _serialize(product)

        if include:
            variant_repo = VariantRepository(self.db)
            type_repo = VariantTypeRepository(self.db)

            if "variants" in include:
                variants = await variant_repo.get_by_product(id)
                data["variants"] = [
                    {
                        "id": str(v.id),
                        "name": v.name,
                        "sku": v.sku,
                        "barcode": v.barcode,
                        "attributes": v.attributes,
                        "cost_price": str(v.cost_price) if v.cost_price is not None else None,
                        "selling_price": str(v.selling_price) if v.selling_price is not None else None,
                        "unit": v.unit,
                        "is_active": v.is_active,
                    }
                    for v in variants
                ]

            if "variant_schema" in include:
                active_types = list(await type_repo.list_active())
                data["variant_schema"] = build_variant_schema(active_types)

        return data

    # ── Create ────────────────────────────────────────────────────────────────

    async def create(self, data: ProductCreate) -> dict[str, Any]:
        # SKU handling
        if data.sku:
            if await self.repo.sku_exists(data.sku):
                raise ConflictException(f"SKU '{data.sku}' already exists")
            sku = data.sku.upper()
        else:
            sku = await self._unique_sku()

        # Barcode uniqueness
        if data.barcode and await self.repo.barcode_exists(data.barcode):
            raise ConflictException(f"Barcode '{data.barcode}' already exists")

        # Category validation
        category_id: uuid.UUID | None = None
        if data.category_id:
            category_id = uuid.UUID(data.category_id)
            cat = await self.cat_repo.get_by_id(category_id)
            if not cat:
                raise NotFoundException("Category not found")

        # Warn if selling < cost
        if data.selling_price < data.cost_price:
            logger.warning(
                "Product '%s': selling_price (%s) < cost_price (%s)",
                data.name,
                data.selling_price,
                data.cost_price,
            )

        product = await self.repo.create(
            {
                "name": data.name,
                "sku": sku,
                "barcode": data.barcode,
                "description": data.description,
                "category_id": category_id,
                "cost_price": data.cost_price,
                "selling_price": data.selling_price,
                "image_url": data.image_url,
                "unit": data.unit,
                "is_active": data.is_active,
            }
        )
        # Auto-create inventory row for the new product
        from app.services.inventory_service import InventoryService  # local import avoids circular
        await InventoryService.ensure_inventory(product.id, self.db)

        # Reload with category
        product = await self.repo.get_by_id_with_category(product.id)
        return _serialize(product)

    # ── Update ────────────────────────────────────────────────────────────────

    async def update(self, id: uuid.UUID, data: ProductUpdate) -> dict[str, Any]:
        product = await self.repo.get_by_id(id)
        if not product:
            raise NotFoundException("Product not found")

        update_data: dict[str, Any] = {}

        if data.name is not None:
            update_data["name"] = data.name
        if data.barcode is not None:
            if await self.repo.barcode_exists(data.barcode, exclude_id=id):
                raise ConflictException(f"Barcode '{data.barcode}' already exists")
            update_data["barcode"] = data.barcode
        if data.description is not None:
            update_data["description"] = data.description
        if "category_id" in data.model_fields_set:
            if data.category_id:
                cat_uuid = uuid.UUID(data.category_id)
                cat = await self.cat_repo.get_by_id(cat_uuid)
                if not cat:
                    raise NotFoundException("Category not found")
                update_data["category_id"] = cat_uuid
            else:
                update_data["category_id"] = None
        if data.cost_price is not None:
            update_data["cost_price"] = data.cost_price
        if data.selling_price is not None:
            update_data["selling_price"] = data.selling_price
        if data.image_url is not None:
            update_data["image_url"] = data.image_url
        if data.unit is not None:
            update_data["unit"] = data.unit
        if data.is_active is not None:
            update_data["is_active"] = data.is_active

        # Warn selling < cost after update
        new_selling = update_data.get("selling_price", product.selling_price)
        new_cost = update_data.get("cost_price", product.cost_price)
        if new_selling < new_cost:
            logger.warning(
                "Product '%s': selling_price (%s) < cost_price (%s)",
                product.name,
                new_selling,
                new_cost,
            )

        await self.repo.update(id, update_data)
        updated = await self.repo.get_by_id_with_category(id)
        return _serialize(updated)

    # ── Delete ────────────────────────────────────────────────────────────────

    async def soft_delete(self, id: uuid.UUID) -> None:
        product = await self.repo.get_by_id(id)
        if not product:
            raise NotFoundException("Product not found")
        await self.repo.soft_delete(id)

    # ── Export ────────────────────────────────────────────────────────────────

    async def export_csv(
        self,
        search: str | None = None,
        category_id: str | None = None,
    ) -> str:
        """Return CSV string of all matching products."""
        cat_uuid = uuid.UUID(category_id) if category_id else None
        products = await self.repo.get_all_for_export(search=search, category_id=cat_uuid)

        output = io.StringIO()
        writer = csv.writer(output)
        writer.writerow(
            ["ID", "Name", "SKU", "Barcode", "Category", "Cost Price", "Selling Price", "Unit", "Active"]
        )
        for p in products:
            writer.writerow(
                [
                    str(p.id),
                    p.name,
                    p.sku,
                    p.barcode or "",
                    p.category.name if p.category else "",
                    str(p.cost_price),
                    str(p.selling_price),
                    p.unit,
                    p.is_active,
                ]
            )
        return output.getvalue()

    # ── Helpers ───────────────────────────────────────────────────────────────

    async def _unique_sku(self) -> str:
        """Generate a SKU that doesn't already exist in the DB."""
        for _ in range(10):
            sku = _generate_sku()
            if not await self.repo.sku_exists(sku):
                return sku
        raise ConflictException("Could not generate a unique SKU — please provide one manually")
