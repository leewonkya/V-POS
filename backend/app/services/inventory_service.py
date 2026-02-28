"""
InventoryService — business logic for stock management.

Public surface used by other modules:
  - ensure_inventory(product_id, db)   — called by ProductService on product create
  - deduct_stock(product_id, qty, ...)  — called by ReceiptService on sale
  - restore_stock(product_id, qty, ...) — called by ReceiptService on refund
"""

import uuid
from typing import Any, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.inventory import Inventory
from app.repositories.inventory_repo import InventoryRepository, StockAdjustmentRepository
from app.repositories.product_repo import ProductRepository
from app.schemas.inventory import (
    StockAdjustRequest,
    StockTakeRequest,
    ThresholdUpdateRequest,
)
from app.utils.exceptions import BadRequestException, NotFoundException
from app.utils.responses import paginated_response, success_response


# ── Serializers ────────────────────────────────────────────────────────────────

def _serialize(inv: Inventory) -> dict[str, Any]:
    return {
        "id": str(inv.id),
        "product_id": str(inv.product_id),
        "product_name": inv.product.name if inv.product else "",
        "product_sku": inv.product.sku if inv.product else "",
        "quantity": inv.quantity,
        "low_stock_threshold": inv.low_stock_threshold,
        "is_low_stock": inv.is_low_stock,
        "last_adjusted_at": inv.last_adjusted_at.isoformat() if inv.last_adjusted_at else None,
        "updated_at": inv.updated_at.isoformat(),
    }


def _serialize_adjustment(adj: Any) -> dict[str, Any]:
    return {
        "id": str(adj.id),
        "product_id": str(adj.product_id),
        "adjustment_type": adj.adjustment_type,
        "quantity": adj.quantity,
        "quantity_before": adj.quantity_before,
        "quantity_after": adj.quantity_after,
        "reason": adj.reason,
        "reference_id": str(adj.reference_id) if adj.reference_id else None,
        "created_by": str(adj.created_by),
        "created_at": adj.created_at.isoformat(),
    }


# ── Service ────────────────────────────────────────────────────────────────────

class InventoryService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.inv_repo = InventoryRepository(db)
        self.adj_repo = StockAdjustmentRepository(db)
        self.prod_repo = ProductRepository(db)

    # ── List ──────────────────────────────────────────────────────────────────

    async def list(
        self,
        page: int = 1,
        page_size: int = 20,
        low_stock_only: bool = False,
        search: Optional[str] = None,
    ) -> dict[str, Any]:
        rows, total = await self.inv_repo.list_all(
            page=page,
            page_size=page_size,
            low_stock_only=low_stock_only,
            search=search,
        )
        return paginated_response(
            data=[_serialize(r) for r in rows],
            total=total,
            page=page,
            page_size=page_size,
        )

    # ── Single product stock ───────────────────────────────────────────────────

    async def get_by_product(self, product_id: uuid.UUID) -> dict[str, Any]:
        inv = await self.inv_repo.get_by_product_id(product_id)
        if not inv:
            raise NotFoundException("Inventory record not found for this product")
        return _serialize(inv)

    # ── History ───────────────────────────────────────────────────────────────

    async def get_history(
        self,
        product_id: uuid.UUID,
        page: int = 1,
        page_size: int = 20,
    ) -> dict[str, Any]:
        # Verify product exists
        product = await self.prod_repo.get_by_id(product_id)
        if not product:
            raise NotFoundException("Product not found")

        adjustments, total = await self.adj_repo.get_history(
            product_id=product_id,
            page=page,
            page_size=page_size,
        )
        return paginated_response(
            data=[_serialize_adjustment(a) for a in adjustments],
            total=total,
            page=page,
            page_size=page_size,
        )

    # ── Manual adjustment ─────────────────────────────────────────────────────

    async def adjust(
        self, data: StockAdjustRequest, actor_id: uuid.UUID
    ) -> dict[str, Any]:
        """
        Manual stock adjustment (IN / OUT / ADJUSTMENT / INITIAL).
        - IN / INITIAL / ADJUSTMENT: adds quantity
        - OUT: deducts quantity (cannot go below 0)
        """
        inv = await self.inv_repo.get_by_product_id(data.product_id)
        if not inv:
            raise NotFoundException("Inventory record not found for this product")

        qty_before = inv.quantity

        if data.adjustment_type in ("IN", "INITIAL", "ADJUSTMENT"):
            delta = data.quantity
        else:  # OUT
            delta = -data.quantity
            if qty_before + delta < 0:
                raise BadRequestException(
                    f"Insufficient stock. Available: {qty_before}, requested deduction: {data.quantity}"
                )

        updated = await self.inv_repo.adjust_quantity(inv, delta)

        await self.adj_repo.create(
            product_id=data.product_id,
            inventory_id=inv.id,
            adjustment_type=data.adjustment_type,
            quantity=delta,
            quantity_before=qty_before,
            quantity_after=updated.quantity,
            reason=data.reason,
            created_by=actor_id,
        )

        return _serialize(updated)

    # ── Stock-take (bulk set) ─────────────────────────────────────────────────

    async def stock_take(
        self, data: StockTakeRequest, actor_id: uuid.UUID
    ) -> dict[str, Any]:
        """
        Set absolute quantities for multiple products in one operation.
        Creates an ADJUSTMENT audit record for each item that changed.
        """
        results = []
        for item in data.items:
            inv = await self.inv_repo.get_by_product_id(item.product_id)
            if not inv:
                raise NotFoundException(
                    f"Inventory not found for product {item.product_id}"
                )

            qty_before = inv.quantity
            reason = item.reason or data.reason or "Periodic stock count"

            updated = await self.inv_repo.set_quantity(inv, item.quantity)

            if qty_before != item.quantity:
                await self.adj_repo.create(
                    product_id=item.product_id,
                    inventory_id=inv.id,
                    adjustment_type="ADJUSTMENT",
                    quantity=item.quantity - qty_before,
                    quantity_before=qty_before,
                    quantity_after=updated.quantity,
                    reason=reason,
                    created_by=actor_id,
                )

            results.append(_serialize(updated))

        return success_response(results, f"{len(results)} product(s) updated")

    # ── Update threshold ──────────────────────────────────────────────────────

    async def update_threshold(
        self, product_id: uuid.UUID, data: ThresholdUpdateRequest
    ) -> dict[str, Any]:
        inv = await self.inv_repo.get_by_product_id(product_id)
        if not inv:
            raise NotFoundException("Inventory record not found for this product")
        updated = await self.inv_repo.update(
            inv.id, {"low_stock_threshold": data.low_stock_threshold}
        )
        # Re-fetch with product loaded
        updated_with_product = await self.inv_repo.get_by_product_id(product_id)
        return _serialize(updated_with_product)

    # ── Internal: called by ProductService on product creation ────────────────

    @staticmethod
    async def ensure_inventory(product_id: uuid.UUID, db: AsyncSession) -> Inventory:
        """
        Create an Inventory row for a new product (quantity=0).
        Called inside the same DB transaction as product creation.
        """
        inv_repo = InventoryRepository(db)
        existing = await inv_repo.get_by_product_id(product_id)
        if existing:
            return existing
        return await inv_repo.create({"product_id": product_id})

    # ── Internal: called by ReceiptService ────────────────────────────────────

    async def deduct_stock(
        self,
        product_id: uuid.UUID,
        quantity: int,
        actor_id: uuid.UUID,
        reference_id: Optional[uuid.UUID] = None,
        reason: str = "Sale",
    ) -> None:
        """Deduct stock for a completed sale. Raises if insufficient."""
        inv = await self.inv_repo.get_by_product_id(product_id)
        if not inv:
            raise NotFoundException(f"No inventory record for product {product_id}")
        if inv.quantity < quantity:
            raise BadRequestException(
                f"Insufficient stock for product {product_id}. "
                f"Available: {inv.quantity}, required: {quantity}"
            )
        qty_before = inv.quantity
        updated = await self.inv_repo.adjust_quantity(inv, -quantity)
        await self.adj_repo.create(
            product_id=product_id,
            inventory_id=inv.id,
            adjustment_type="SALE",
            quantity=-quantity,
            quantity_before=qty_before,
            quantity_after=updated.quantity,
            reason=reason,
            reference_id=reference_id,
            created_by=actor_id,
        )

    async def restore_stock(
        self,
        product_id: uuid.UUID,
        quantity: int,
        actor_id: uuid.UUID,
        reference_id: Optional[uuid.UUID] = None,
        reason: str = "Refund",
    ) -> None:
        """Restore stock for a refunded sale."""
        inv = await self.inv_repo.get_by_product_id(product_id)
        if not inv:
            raise NotFoundException(f"No inventory record for product {product_id}")
        qty_before = inv.quantity
        updated = await self.inv_repo.adjust_quantity(inv, quantity)
        await self.adj_repo.create(
            product_id=product_id,
            inventory_id=inv.id,
            adjustment_type="REFUND",
            quantity=quantity,
            quantity_before=qty_before,
            quantity_after=updated.quantity,
            reason=reason,
            reference_id=reference_id,
            created_by=actor_id,
        )
