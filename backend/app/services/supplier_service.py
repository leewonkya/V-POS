"""
SupplierService — business logic for suppliers and product-supplier links.
"""

import uuid
from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.supplier import ProductSupplier, Supplier
from app.repositories.product_repo import ProductRepository
from app.repositories.supplier_repo import SupplierRepository
from app.schemas.supplier import ProductSupplierLink, SupplierCreate, SupplierUpdate
from app.utils.exceptions import BadRequestException, ConflictException, NotFoundException
from app.utils.responses import paginated_response


# ── Serializers ───────────────────────────────────────────────────────────────

def _serialize_list(supplier: Supplier, product_count: int = 0) -> dict[str, Any]:
    return {
        "id": str(supplier.id),
        "name": supplier.name,
        "contact_person": supplier.contact_person,
        "phone": supplier.phone,
        "email": supplier.email,
        "tax_code": supplier.tax_code,
        "is_active": supplier.is_active,
        "product_count": product_count,
        "created_at": supplier.created_at.isoformat(),
    }


def _serialize_detail(supplier: Supplier) -> dict[str, Any]:
    products = []
    for ps in (supplier.product_suppliers or []):
        if ps.product and not ps.product.is_deleted:
            products.append(
                {
                    "id": str(ps.product.id),
                    "name": ps.product.name,
                    "sku": ps.product.sku,
                    "supply_price": str(ps.supply_price),
                    "is_primary": ps.is_primary,
                }
            )
    return {
        "id": str(supplier.id),
        "name": supplier.name,
        "contact_person": supplier.contact_person,
        "phone": supplier.phone,
        "email": supplier.email,
        "address": supplier.address,
        "tax_code": supplier.tax_code,
        "notes": supplier.notes,
        "is_active": supplier.is_active,
        "products": products,
        "created_at": supplier.created_at.isoformat(),
        "updated_at": supplier.updated_at.isoformat(),
    }


def _serialize_link(ps: ProductSupplier) -> dict[str, Any]:
    return {
        "product_id": str(ps.product_id),
        "supplier_id": str(ps.supplier_id),
        "supplier_name": ps.supplier.name if ps.supplier else "",
        "supply_price": str(ps.supply_price),
        "is_primary": ps.is_primary,
        "created_at": ps.created_at.isoformat(),
    }


# ── Service ───────────────────────────────────────────────────────────────────

class SupplierService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = SupplierRepository(db)
        self.product_repo = ProductRepository(db)

    # ── List ──────────────────────────────────────────────────────────────────

    async def list(
        self,
        page: int = 1,
        page_size: int = 20,
        search: str | None = None,
        is_active: bool | None = None,
    ) -> dict[str, Any]:
        suppliers, total = await self.repo.search(
            page=page, page_size=page_size, search=search, is_active=is_active
        )
        items = []
        for s in suppliers:
            count = await self.repo.count_product_links(s.id)
            items.append(_serialize_list(s, count))
        return paginated_response(data=items, total=total, page=page, page_size=page_size)

    # ── Get detail ────────────────────────────────────────────────────────────

    async def get_by_id(self, id: uuid.UUID) -> dict[str, Any]:
        supplier = await self.repo.get_with_products(id)
        if not supplier:
            raise NotFoundException("Supplier not found")
        return _serialize_detail(supplier)

    # ── Create ────────────────────────────────────────────────────────────────

    async def create(self, data: SupplierCreate) -> dict[str, Any]:
        # Tax code uniqueness (if provided)
        if data.tax_code:
            if await self.repo.get_by_tax_code(data.tax_code):
                raise ConflictException(f"Tax code '{data.tax_code}' already registered")

        supplier = await self.repo.create(
            {
                "name": data.name,
                "contact_person": data.contact_person,
                "phone": data.phone,
                "email": str(data.email) if data.email else None,
                "address": data.address,
                "tax_code": data.tax_code or None,
                "notes": data.notes,
                "is_active": data.is_active,
            }
        )
        return _serialize_list(supplier, 0)

    # ── Update ────────────────────────────────────────────────────────────────

    async def update(self, id: uuid.UUID, data: SupplierUpdate) -> dict[str, Any]:
        supplier = await self.repo.get_by_id(id)
        if not supplier:
            raise NotFoundException("Supplier not found")

        update_data: dict[str, Any] = {}
        for field in ("name", "contact_person", "phone", "address", "notes", "is_active"):
            val = getattr(data, field, None)
            if val is not None:
                update_data[field] = val
        if data.email is not None:
            update_data["email"] = str(data.email)
        if "tax_code" in data.model_fields_set:
            if data.tax_code:
                existing = await self.repo.get_by_tax_code(data.tax_code)
                if existing and existing.id != id:
                    raise ConflictException(f"Tax code '{data.tax_code}' already registered")
                update_data["tax_code"] = data.tax_code
            else:
                update_data["tax_code"] = None

        await self.repo.update(id, update_data)
        refreshed = await self.repo.get_with_products(id)
        return _serialize_detail(refreshed)

    # ── Delete ────────────────────────────────────────────────────────────────

    async def soft_delete(self, id: uuid.UUID) -> None:
        supplier = await self.repo.get_by_id(id)
        if not supplier:
            raise NotFoundException("Supplier not found")

        # Future-proof: block if supplier has active purchase orders
        # (purchase orders module not yet built — stub always passes)
        # active_orders = await self.purchase_order_repo.count_active(id)
        # if active_orders > 0:
        #     raise BadRequestException("Cannot delete supplier with active purchase orders")

        await self.repo.soft_delete(id)

    # ── Supplier's product list ───────────────────────────────────────────────

    async def get_supplier_products(self, supplier_id: uuid.UUID) -> list[dict[str, Any]]:
        supplier = await self.repo.get_with_products(supplier_id)
        if not supplier:
            raise NotFoundException("Supplier not found")
        products = []
        for ps in (supplier.product_suppliers or []):
            if ps.product and not ps.product.is_deleted:
                products.append(
                    {
                        "id": str(ps.product.id),
                        "name": ps.product.name,
                        "sku": ps.product.sku,
                        "category_id": str(ps.product.category_id) if ps.product.category_id else None,
                        "selling_price": str(ps.product.selling_price),
                        "supply_price": str(ps.supply_price),
                        "is_primary": ps.is_primary,
                    }
                )
        return products

    # ── Product-Supplier link ─────────────────────────────────────────────────

    async def link_supplier(
        self, product_id: uuid.UUID, data: ProductSupplierLink
    ) -> dict[str, Any]:
        """Link a supplier to a product (or update existing link)."""
        product = await self.product_repo.get_by_id(product_id)
        if not product:
            raise NotFoundException("Product not found")

        supplier_uuid = uuid.UUID(data.supplier_id)
        supplier = await self.repo.get_by_id(supplier_uuid)
        if not supplier:
            raise NotFoundException("Supplier not found")

        existing = await self.repo.get_product_supplier_link(product_id, supplier_uuid)
        if existing:
            # Update existing link
            existing.supply_price = data.supply_price
            existing.is_primary = data.is_primary
            existing.created_at = datetime.now(timezone.utc)
            await self.db.flush()
            link = existing
        else:
            link = ProductSupplier(
                product_id=product_id,
                supplier_id=supplier_uuid,
                supply_price=data.supply_price,
                is_primary=data.is_primary,
            )
            self.db.add(link)
            await self.db.flush()

        # Reload with supplier
        link_with_supplier = await self.repo.get_product_supplier_link(product_id, supplier_uuid)
        from sqlalchemy.orm import selectinload
        from sqlalchemy import select
        from app.models.supplier import ProductSupplier as PS
        result = await self.db.execute(
            select(PS)
            .options(selectinload(PS.supplier))
            .where(PS.product_id == product_id, PS.supplier_id == supplier_uuid)
        )
        link_loaded = result.scalar_one()
        return _serialize_link(link_loaded)

    async def unlink_supplier(self, product_id: uuid.UUID, supplier_id: uuid.UUID) -> None:
        """Remove a supplier link from a product."""
        link = await self.repo.get_product_supplier_link(product_id, supplier_id)
        if not link:
            raise NotFoundException("Supplier link not found for this product")
        await self.db.delete(link)
        await self.db.flush()

    async def get_product_suppliers(self, product_id: uuid.UUID) -> list[dict[str, Any]]:
        """All suppliers linked to a product."""
        product = await self.product_repo.get_by_id(product_id)
        if not product:
            raise NotFoundException("Product not found")
        links = await self.repo.get_product_suppliers(product_id)
        return [
            {
                "supplier_id": str(ps.supplier_id),
                "supplier_name": ps.supplier.name if ps.supplier else "",
                "supplier_phone": ps.supplier.phone if ps.supplier else "",
                "supply_price": str(ps.supply_price),
                "is_primary": ps.is_primary,
                "created_at": ps.created_at.isoformat(),
            }
            for ps in links
            if ps.supplier and not ps.supplier.is_deleted
        ]
