import uuid
from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import require_permission
from app.models.user import User
from app.schemas.product import ProductCreate, ProductUpdate
from app.schemas.supplier import ProductSupplierLink
from app.schemas.variant import VariantCreate, VariantUpdate
from app.services.product_service import ProductService
from app.services.supplier_service import SupplierService
from app.services.variant_service import VariantService
from app.utils.responses import success_response

router = APIRouter(prefix="/products", tags=["Products"])


@router.get("", status_code=status.HTTP_200_OK)
async def list_products(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: Optional[str] = Query(default=None, description="Search by name, SKU, or barcode"),
    category_id: Optional[uuid.UUID] = Query(default=None),
    is_active: Optional[bool] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("products:read")),
):
    """Paginated product list with optional search and filters."""
    svc = ProductService(db)
    return await svc.list(
        page=page,
        page_size=page_size,
        search=search,
        category_id=str(category_id) if category_id else None,
        is_active=is_active,
    )


@router.get("/export", status_code=status.HTTP_200_OK)
async def export_products(
    search: Optional[str] = Query(default=None),
    category_id: Optional[uuid.UUID] = Query(default=None),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("products:read")),
):
    """Export all matching products as a CSV file download."""
    svc = ProductService(db)
    csv_content = await svc.export_csv(
        search=search,
        category_id=str(category_id) if category_id else None,
    )
    return Response(
        content=csv_content,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=products.csv"},
    )


@router.get("/{id}", status_code=status.HTTP_200_OK)
async def get_product(
    id: uuid.UUID,
    include: Optional[str] = Query(
        default=None,
        description="Comma-separated extras: variants, variant_schema",
    ),
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("products:read")),
):
    """
    Get a single product with category info.

    Use `?include=variants,variant_schema` to also receive:
    - **variants** — all active variants for this product
    - **variant_schema** — dynamic form schema (active types + allowed select values)
    """
    svc = ProductService(db)
    include_set = {s.strip() for s in include.split(",")} if include else None
    data = await svc.get_by_id(id, include=include_set)
    return success_response(data, "Product retrieved")


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_product(
    body: ProductCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("products:write")),
):
    """
    Create a product.
    - SKU is auto-generated (PRD-XXXXXX) if not provided.
    - selling_price < cost_price is allowed but logged as a warning.
    """
    svc = ProductService(db)
    data = await svc.create(body)
    return success_response(data, "Product created", status_code=201)


@router.patch("/{id}", status_code=status.HTTP_200_OK)
async def update_product(
    id: uuid.UUID,
    body: ProductUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("products:write")),
):
    """Partially update a product. Only provided fields are changed."""
    svc = ProductService(db)
    data = await svc.update(id, body)
    return success_response(data, "Product updated")


@router.delete("/{id}", status_code=status.HTTP_200_OK)
async def delete_product(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("products:delete")),
):
    """Soft-delete a product (is_deleted=True). Does not remove inventory records."""
    svc = ProductService(db)
    await svc.soft_delete(id)
    return success_response(None, "Product deleted")


# ── Product-Supplier links ─────────────────────────────────────────────────────

@router.get("/{id}/suppliers", status_code=status.HTTP_200_OK)
async def get_product_suppliers(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("products:read")),
):
    """List all suppliers linked to this product (with supply prices)."""
    svc = SupplierService(db)
    data = await svc.get_product_suppliers(id)
    return success_response(data, "Product suppliers retrieved")


@router.post("/{id}/suppliers", status_code=status.HTTP_201_CREATED)
async def link_supplier(
    id: uuid.UUID,
    body: ProductSupplierLink,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("products:write")),
):
    """
    Link a supplier to a product with a supply price.
    If the link already exists, updates the supply_price and is_primary flag.
    """
    svc = SupplierService(db)
    data = await svc.link_supplier(id, body)
    return success_response(data, "Supplier linked to product", status_code=201)


@router.delete("/{id}/suppliers/{supplier_id}", status_code=status.HTTP_200_OK)
async def unlink_supplier(
    id: uuid.UUID,
    supplier_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("products:write")),
):
    """Remove a supplier link from a product."""
    svc = SupplierService(db)
    await svc.unlink_supplier(id, supplier_id)
    return success_response(None, "Supplier unlinked from product")


# ── Product Variants ──────────────────────────────────────────────────────────

@router.get("/{id}/variants", status_code=status.HTTP_200_OK)
async def list_variants(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("products:read")),
):
    """List all variants for a product."""
    svc = VariantService(db)
    return await svc.list_for_product(id)


@router.post("/{id}/variants", status_code=status.HTTP_201_CREATED)
async def create_variant(
    id: uuid.UUID,
    body: VariantCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("products:write")),
):
    """
    Create a variant for a product.
    - SKU is auto-generated ({parent_sku}-{XXXX}) if not provided.
    - An Inventory row (quantity=0) is automatically created for the variant.
    """
    svc = VariantService(db)
    return await svc.create(id, body)


@router.patch("/{id}/variants/{variant_id}", status_code=status.HTTP_200_OK)
async def update_variant(
    id: uuid.UUID,
    variant_id: uuid.UUID,
    body: VariantUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("products:write")),
):
    """Partially update a variant. Only provided fields are changed."""
    svc = VariantService(db)
    return await svc.update(id, variant_id, body)


@router.delete("/{id}/variants/{variant_id}", status_code=status.HTTP_200_OK)
async def delete_variant(
    id: uuid.UUID,
    variant_id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("products:delete")),
):
    """Soft-delete a variant."""
    svc = VariantService(db)
    await svc.soft_delete(id, variant_id)
    return success_response(None, "Variant deleted")
