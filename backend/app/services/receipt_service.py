"""
ReceiptService — atomic POS sale and refund processing.

Sale flow (all within one DB transaction)
------------------------------------------
1.  Resolve customer  (default → Guest)
2.  Load + validate all products (active, exist)
3.  Pre-check stock for ALL items — fail fast, before any writes
4.  Calculate totals
5.  Validate amount_paid >= final_amount
6.  Generate receipt_number
7.  Create Receipt row
8.  Create ReceiptItem rows (product snapshots)
9.  Deduct stock per item → StockAdjustment(SALE) via InventoryService
10. Create PaymentTransaction row(s)
11. Update customer total_spent + loyalty points  (skipped for Guest)
12. Return full receipt detail

Refund flow (full refund only)
-------------------------------
1.  Load receipt, assert status=PAID
2.  Restore stock per item → StockAdjustment(SALE_REFUND) via InventoryService
3.  Set receipt.payment_status = REFUNDED
4.  Create PaymentTransaction(REFUND) row
5.  Reverse customer spending + loyalty   (skipped for Guest)
"""

import math
import uuid
from decimal import Decimal
from typing import Any, Optional

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.receipt import Receipt
from app.repositories.customer_repo import LOYALTY_POINTS_PER_VND, CustomerRepository
from app.repositories.inventory_repo import InventoryRepository
from app.repositories.product_repo import ProductRepository
from app.repositories.receipt_repo import (
    PaymentTransactionRepository,
    ReceiptItemRepository,
    ReceiptRepository,
)
from app.schemas.receipt import CreateSaleRequest, RefundRequest
from app.services.inventory_service import InventoryService
from app.utils.exceptions import BadRequestException, NotFoundException
from app.utils.responses import paginated_response, success_response


# ── Serializers ────────────────────────────────────────────────────────────────

def _fmt(d: Decimal) -> str:
    return str(d)


def _serialize_item(item: Any) -> dict:
    return {
        "id": str(item.id),
        "product_id": str(item.product_id) if item.product_id else None,
        "product_name": item.product_name,
        "product_sku": item.product_sku,
        "unit_price": _fmt(item.unit_price),
        "quantity": item.quantity,
        "discount": _fmt(item.discount),
        "subtotal": _fmt(item.subtotal),
    }


def _serialize_payment(tx: Any) -> dict:
    return {
        "id": str(tx.id),
        "amount": _fmt(tx.amount),
        "payment_method": tx.payment_method,
        "transaction_ref": tx.transaction_ref,
        "status": tx.status,
        "paid_at": tx.paid_at.isoformat(),
    }


def _serialize_list(r: Any) -> dict:
    return {
        "id": str(r.id),
        "receipt_number": r.receipt_number,
        "customer_id": str(r.customer_id),
        "customer_name": r.customer.name if r.customer else "",
        "final_amount": _fmt(r.final_amount),
        "payment_method": r.payment_method,
        "payment_status": r.payment_status,
        "created_at": r.created_at.isoformat(),
    }


def _serialize_detail(r: Any) -> dict:
    return {
        "id": str(r.id),
        "receipt_number": r.receipt_number,
        "customer_id": str(r.customer_id),
        "customer_name": r.customer.name if r.customer else "",
        "subtotal": _fmt(r.subtotal),
        "discount_amount": _fmt(r.discount_amount),
        "tax_amount": _fmt(r.tax_amount),
        "final_amount": _fmt(r.final_amount),
        "amount_paid": _fmt(r.amount_paid),
        "change_given": _fmt(r.change_given),
        "payment_method": r.payment_method,
        "payment_status": r.payment_status,
        "notes": r.notes,
        "created_by": str(r.created_by),
        "created_at": r.created_at.isoformat(),
        "updated_at": r.updated_at.isoformat(),
        "items": [_serialize_item(i) for i in r.items],
        "payments": [_serialize_payment(p) for p in r.payments],
    }


# ── Service ────────────────────────────────────────────────────────────────────

class ReceiptService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.receipt_repo = ReceiptRepository(db)
        self.item_repo = ReceiptItemRepository(db)
        self.payment_repo = PaymentTransactionRepository(db)
        self.product_repo = ProductRepository(db)
        self.customer_repo = CustomerRepository(db)
        self.inv_repo = InventoryRepository(db)
        self.inv_svc = InventoryService(db)

    # ── List ──────────────────────────────────────────────────────────────────

    async def list(
        self,
        page: int = 1,
        page_size: int = 20,
        customer_id: Optional[uuid.UUID] = None,
        payment_status: Optional[str] = None,
        payment_method: Optional[str] = None,
        search: Optional[str] = None,
    ) -> dict[str, Any]:
        rows, total = await self.receipt_repo.list_receipts(
            page=page,
            page_size=page_size,
            customer_id=customer_id,
            payment_status=payment_status,
            payment_method=payment_method,
            search=search,
        )
        return paginated_response(
            data=[_serialize_list(r) for r in rows],
            total=total,
            page=page,
            page_size=page_size,
        )

    # ── Get detail ─────────────────────────────────────────────────────────────

    async def get_by_id(self, id: uuid.UUID) -> dict[str, Any]:
        receipt = await self.receipt_repo.get_with_detail(id)
        if not receipt:
            raise NotFoundException("Receipt not found")
        return _serialize_detail(receipt)

    # ── Create sale (atomic) ──────────────────────────────────────────────────

    async def create_sale(
        self, data: CreateSaleRequest, actor_id: uuid.UUID
    ) -> dict[str, Any]:
        # ── 1. Resolve customer ────────────────────────────────────────────────
        if data.customer_id:
            customer = await self.customer_repo.get_by_id(data.customer_id)
            if not customer:
                raise NotFoundException("Customer not found")
        else:
            customer = await self.customer_repo.get_guest()
            if not customer:
                raise NotFoundException("Guest customer not found — run seed script")

        # ── 2. Load products ───────────────────────────────────────────────────
        resolved: list[dict] = []
        for item in data.items:
            product = await self.product_repo.get_by_id(item.product_id)
            if not product:
                raise NotFoundException(f"Product {item.product_id} not found")
            if not product.is_active:
                raise BadRequestException(f"Product '{product.name}' is inactive")
            item_subtotal = product.selling_price * item.quantity - item.discount
            if item_subtotal < 0:
                raise BadRequestException(
                    f"Item discount ({item.discount}) exceeds item total "
                    f"for '{product.name}'"
                )
            resolved.append({
                "product": product,
                "quantity": item.quantity,
                "discount": item.discount,
                "subtotal": item_subtotal,
            })

        # ── 3. Pre-check ALL stock before writing anything ─────────────────────
        for r in resolved:
            inv = await self.inv_repo.get_by_product_id(r["product"].id)
            if not inv or inv.quantity < r["quantity"]:
                available = inv.quantity if inv else 0
                raise BadRequestException(
                    f"Insufficient stock for '{r['product'].name}'. "
                    f"Available: {available}, requested: {r['quantity']}"
                )

        # ── 4. Calculate totals ────────────────────────────────────────────────
        subtotal = sum(r["subtotal"] for r in resolved)
        final_amount = subtotal - data.discount_amount + data.tax_amount
        if final_amount < 0:
            raise BadRequestException("Order discount exceeds subtotal")

        # ── 5. Validate payment ────────────────────────────────────────────────
        if data.amount_paid < final_amount:
            raise BadRequestException(
                f"amount_paid ({data.amount_paid}) is less than final_amount ({final_amount})"
            )
        change_given = data.amount_paid - final_amount

        # ── 6. Generate receipt number ─────────────────────────────────────────
        receipt_number = await self.receipt_repo.next_receipt_number()

        # ── 7. Create Receipt ──────────────────────────────────────────────────
        receipt = await self.receipt_repo.create({
            "receipt_number": receipt_number,
            "customer_id": customer.id,
            "subtotal": subtotal,
            "discount_amount": data.discount_amount,
            "tax_amount": data.tax_amount,
            "final_amount": final_amount,
            "amount_paid": data.amount_paid,
            "change_given": change_given,
            "payment_method": data.payment_method,
            "payment_status": "PAID",
            "notes": data.notes,
            "created_by": actor_id,
        })

        # ── 8. Create ReceiptItems ─────────────────────────────────────────────
        for r in resolved:
            product = r["product"]
            await self.item_repo.create({
                "receipt_id": receipt.id,
                "product_id": product.id,
                "product_name": product.name,
                "product_sku": product.sku,
                "unit_price": product.selling_price,
                "quantity": r["quantity"],
                "discount": r["discount"],
                "subtotal": r["subtotal"],
            })

        # ── 9. Deduct stock per item ───────────────────────────────────────────
        for r in resolved:
            await self.inv_svc.deduct_stock(
                product_id=r["product"].id,
                quantity=r["quantity"],
                actor_id=actor_id,
                reference_id=receipt.id,
                reason=f"POS sale — {receipt_number}",
            )

        # ── 10. Create PaymentTransaction(s) ──────────────────────────────────
        if data.payment_method == "MIXED" and data.payments:
            for p in data.payments:
                await self.payment_repo.create({
                    "receipt_id": receipt.id,
                    "amount": p.amount,
                    "payment_method": p.payment_method,
                    "transaction_ref": p.transaction_ref,
                    "status": "SUCCESS",
                })
        else:
            await self.payment_repo.create({
                "receipt_id": receipt.id,
                "amount": final_amount,
                "payment_method": data.payment_method,
                "transaction_ref": data.transaction_ref,
                "status": "SUCCESS",
            })

        # ── 11. Update customer spending + loyalty ─────────────────────────────
        if not customer.is_guest:
            loyalty_earned = math.floor(float(final_amount) / LOYALTY_POINTS_PER_VND)
            await self.customer_repo.add_spending(
                customer_id=customer.id,
                amount=final_amount,
                loyalty_points_delta=loyalty_earned,
            )

        # ── 12. Return full detail ─────────────────────────────────────────────
        full = await self.receipt_repo.get_with_detail(receipt.id)
        return _serialize_detail(full)

    # ── Full refund ────────────────────────────────────────────────────────────

    async def refund(
        self, id: uuid.UUID, data: RefundRequest, actor_id: uuid.UUID
    ) -> dict[str, Any]:
        """
        Process a full refund for a PAID receipt.
        - Restores stock for all items
        - Sets receipt status to REFUNDED
        - Reverses customer spending + loyalty points
        - Creates a REFUND PaymentTransaction
        """
        receipt = await self.receipt_repo.get_with_detail(id)
        if not receipt:
            raise NotFoundException("Receipt not found")
        if receipt.payment_status != "PAID":
            raise BadRequestException(
                f"Cannot refund a receipt with status '{receipt.payment_status}'"
            )

        reason = data.reason or f"Refund for {receipt.receipt_number}"

        # ── Restore stock ──────────────────────────────────────────────────────
        for item in receipt.items:
            if item.product_id:
                await self.inv_svc.restore_stock(
                    product_id=item.product_id,
                    quantity=item.quantity,
                    actor_id=actor_id,
                    reference_id=receipt.id,
                    reason=reason,
                )

        # ── Mark receipt as REFUNDED ───────────────────────────────────────────
        await self.receipt_repo.update(receipt.id, {"payment_status": "REFUNDED"})

        # ── Create REFUND payment transaction ──────────────────────────────────
        await self.payment_repo.create({
            "receipt_id": receipt.id,
            "amount": receipt.final_amount,
            "payment_method": "REFUND",
            "transaction_ref": None,
            "status": "SUCCESS",
        })

        # ── Reverse customer spending + loyalty ───────────────────────────────
        customer = await self.customer_repo.get_by_id(receipt.customer_id)
        if customer and not customer.is_guest:
            loyalty_earned = math.floor(float(receipt.final_amount) / LOYALTY_POINTS_PER_VND)
            await self.customer_repo.add_spending(
                customer_id=customer.id,
                amount=-receipt.final_amount,          # negative = deduct
                loyalty_points_delta=-loyalty_earned,  # negative = remove points
            )

        full = await self.receipt_repo.get_with_detail(receipt.id)
        return _serialize_detail(full)

    # ── Print-ready data ───────────────────────────────────────────────────────

    async def get_print_data(self, id: uuid.UUID) -> dict[str, Any]:
        """
        Return receipt data structured for a thermal printer / PDF render.
        Currently the same as detail — add printer-specific fields here as needed.
        """
        receipt = await self.receipt_repo.get_with_detail(id)
        if not receipt:
            raise NotFoundException("Receipt not found")
        data = _serialize_detail(receipt)
        data["print_ready"] = True
        return data
