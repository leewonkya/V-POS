"""
InventoryService — business logic for stock management.

Public API used by other modules
---------------------------------
  InventoryService.ensure_inventory(product_id, db)
      Called by ProductService after creating a product.

  svc.deduct_stock(product_id, qty, actor_id, reference_id, reason)
      Called by ReceiptService when a sale is confirmed.
      Creates a SALE adjustment linked to the receipt.

  svc.restore_stock(product_id, qty, actor_id, reference_id, reason)
      Called by ReceiptService when a refund is processed.
      Creates a SALE_REFUND adjustment linked to the receipt.
"""

import uuid
from typing import Any, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.inventory import (
    INBOUND_TYPES,
    MANUAL_TYPES,
    OUTBOUND_TYPES,
    REF_RECEIPT,
    Inventory,
)
from app.repositories.inventory_repo import InventoryRepository, StockAdjustmentRepository
from app.repositories.product_repo import ProductRepository
from app.schemas.inventory import StockAdjustRequest, StockTakeRequest, ThresholdUpdateRequest
from app.utils.exceptions import BadRequestException, NotFoundException
from app.utils.responses import paginated_response, success_response


# ── Serializers ────────────────────────────────────────────────────────────────

def _serialize(inv: Inventory) -> dict[str, Any]:
    return {
        "id": str(inv.id),
        "product_id": str(inv.product_id),
        "variant_id": str(inv.variant_id) if inv.variant_id else None,
        "product_name": inv.product.name if inv.product else "",
        "product_sku": inv.product.sku if inv.product else "",
        "variant_name": inv.variant.name if inv.variant else None,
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
        "variant_id": str(adj.variant_id) if adj.variant_id else None,
        "adjustment_type": adj.adjustment_type,
        "quantity": adj.quantity,           # signed delta
        "quantity_before": adj.quantity_before,
        "quantity_after": adj.quantity_after,
        "reason": adj.reason,
        "reference_type": adj.reference_type,
        "reference_id": str(adj.reference_id) if adj.reference_id else None,
        "created_by": str(adj.created_by),
        "created_at": adj.created_at.isoformat(),
    }


# ── Helpers ────────────────────────────────────────────────────────────────────

def _compute_delta(adjustment_type: str, quantity: int) -> int:
    """
    Convert (type, absolute_quantity) → signed delta.

    - INBOUND types  : +quantity
    - OUTBOUND types : -quantity
    - ADJUSTMENT     : quantity is already signed (can be + or -)
    """
    if adjustment_type in INBOUND_TYPES:
        return quantity          # positive
    if adjustment_type in OUTBOUND_TYPES:
        return -quantity         # negative
    # ADJUSTMENT — caller passes a signed int
    return quantity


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

    async def get_by_product(
        self,
        product_id: uuid.UUID,
        variant_id: Optional[uuid.UUID] = None,
    ) -> dict[str, Any]:
        inv = await self.inv_repo.get_by_product_id(product_id, variant_id)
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
        product = await self.prod_repo.get_by_id(product_id)
        if not product:
            raise NotFoundException("Product not found")

        adjustments, total = await self.adj_repo.get_history(
            product_id=product_id, page=page, page_size=page_size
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
        Manual stock adjustment submitted via the API.
        Type → direction mapping:
          PURCHASE, INITIAL                  → INBOUND  (stock added)
          DISPOSAL, SUPPLIER_RETURN          → OUTBOUND (stock deducted)
          ADJUSTMENT                         → signed quantity (validated by schema)
        """
        inv = await self.inv_repo.get_by_product_id(data.product_id, None)
        if not inv:
            raise NotFoundException("Inventory record not found for this product")

        delta = _compute_delta(data.adjustment_type, data.quantity)
        qty_before = inv.quantity

        if qty_before + delta < 0:
            raise BadRequestException(
                f"Insufficient stock. Available: {qty_before}, "
                f"requested deduction: {abs(delta)}"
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
            reference_type=None,
            reference_id=None,
        )

        return _serialize(updated)

    # ── Stock-take (bulk set absolute quantities) ─────────────────────────────

    async def stock_take(
        self, data: StockTakeRequest, actor_id: uuid.UUID
    ) -> dict[str, Any]:
        """
        Set absolute quantities for multiple products at once.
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
                delta = item.quantity - qty_before
                await self.adj_repo.create(
                    product_id=item.product_id,
                    inventory_id=inv.id,
                    adjustment_type="ADJUSTMENT",
                    quantity=delta,
                    quantity_before=qty_before,
                    quantity_after=updated.quantity,
                    reason=reason,
                    created_by=actor_id,
                    reference_type=None,
                    reference_id=None,
                )

            results.append(_serialize(updated))

        return success_response(results, f"{len(results)} product(s) updated")

    # ── Update low-stock threshold ─────────────────────────────────────────────

    async def update_threshold(
        self, product_id: uuid.UUID, data: ThresholdUpdateRequest
    ) -> dict[str, Any]:
        inv = await self.inv_repo.get_by_product_id(product_id)
        if not inv:
            raise NotFoundException("Inventory record not found for this product")
        await self.inv_repo.update(inv.id, {"low_stock_threshold": data.low_stock_threshold})
        updated = await self.inv_repo.get_by_product_id(product_id)
        return _serialize(updated)

    # ── Internal: called by ProductService on product creation ────────────────

    @staticmethod
    async def ensure_inventory(
        product_id: uuid.UUID,
        db: AsyncSession,
        variant_id: Optional[uuid.UUID] = None,
    ) -> Inventory:
        """
        Create an Inventory row for a new product or variant (quantity=0).
        Called inside the same DB transaction as product/variant creation.
        Idempotent — returns existing row if already present.
        """
        inv_repo = InventoryRepository(db)
        existing = await inv_repo.get_by_product_id(product_id, variant_id)
        if existing:
            return existing
        return await inv_repo.create({"product_id": product_id, "variant_id": variant_id})

    # ── Internal: called by ReceiptService (SALE) ─────────────────────────────

    async def deduct_stock(
        self,
        product_id: uuid.UUID,
        quantity: int,
        actor_id: uuid.UUID,
        reference_id: Optional[uuid.UUID] = None,
        reason: str = "POS sale",
        variant_id: Optional[uuid.UUID] = None,
    ) -> None:
        """
        Deduct stock when a sale is confirmed.
        Creates a SALE adjustment linked to the receipt.
        Raises BadRequestException if stock is insufficient.
        """
        inv = await self.inv_repo.get_by_product_id(product_id, variant_id)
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
            variant_id=variant_id,
            inventory_id=inv.id,
            adjustment_type="SALE",
            quantity=-quantity,             # signed delta
            quantity_before=qty_before,
            quantity_after=updated.quantity,
            reason=reason,
            created_by=actor_id,
            reference_type=REF_RECEIPT,
            reference_id=reference_id,
        )

    # ── Internal: called by ReceiptService (REFUND) ───────────────────────────

    async def restore_stock(
        self,
        product_id: uuid.UUID,
        quantity: int,
        actor_id: uuid.UUID,
        reference_id: Optional[uuid.UUID] = None,
        reason: str = "Refund — stock restored",
        variant_id: Optional[uuid.UUID] = None,
    ) -> None:
        """
        Restore stock when a sale is refunded.
        Creates a SALE_REFUND adjustment linked to the receipt.
        """
        inv = await self.inv_repo.get_by_product_id(product_id, variant_id)
        if not inv:
            raise NotFoundException(f"No inventory record for product {product_id}")

        qty_before = inv.quantity
        updated = await self.inv_repo.adjust_quantity(inv, quantity)

        await self.adj_repo.create(
            product_id=product_id,
            variant_id=variant_id,
            inventory_id=inv.id,
            adjustment_type="SALE_REFUND",
            quantity=quantity,              # signed delta (positive = restoring)
            quantity_before=qty_before,
            quantity_after=updated.quantity,
            reason=reason,
            created_by=actor_id,
            reference_type=REF_RECEIPT,
            reference_id=reference_id,
        )
