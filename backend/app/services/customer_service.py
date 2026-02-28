"""
CustomerService — business logic for customers and loyalty management.
"""

import uuid
from decimal import Decimal
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.models.customer import Customer
from app.repositories.customer_repo import (
    LOYALTY_POINTS_PER_VND,
    VIP_THRESHOLD_VND,
    CustomerRepository,
)
from app.schemas.customer import CustomerCreate, CustomerUpdate, LoyaltyAdjust
from app.utils.exceptions import BadRequestException, ConflictException, NotFoundException
from app.utils.responses import paginated_response


# ── Serializers ───────────────────────────────────────────────────────────────

def _serialize_list(c: Customer) -> dict[str, Any]:
    return {
        "id": str(c.id),
        "name": c.name,
        "phone": c.phone,
        "email": c.email,
        "customer_group": c.customer_group,
        "loyalty_points": c.loyalty_points,
        "total_spent": str(c.total_spent),
        "is_guest": c.is_guest,
        "created_at": c.created_at.isoformat(),
    }


def _serialize_detail(c: Customer) -> dict[str, Any]:
    return {
        "id": str(c.id),
        "name": c.name,
        "phone": c.phone,
        "email": c.email,
        "address": c.address,
        "customer_group": c.customer_group,
        "loyalty_points": c.loyalty_points,
        "total_spent": str(c.total_spent),
        "notes": c.notes,
        "is_guest": c.is_guest,
        "created_at": c.created_at.isoformat(),
        "updated_at": c.updated_at.isoformat(),
    }


# ── Service ───────────────────────────────────────────────────────────────────

class CustomerService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = CustomerRepository(db)

    # ── List ──────────────────────────────────────────────────────────────────

    async def list(
        self,
        page: int = 1,
        page_size: int = 20,
        search: str | None = None,
        customer_group: str | None = None,
    ) -> dict[str, Any]:
        customers, total = await self.repo.search(
            page=page,
            page_size=page_size,
            search=search,
            customer_group=customer_group,
        )
        return paginated_response(
            data=[_serialize_list(c) for c in customers],
            total=total,
            page=page,
            page_size=page_size,
        )

    # ── Get detail ────────────────────────────────────────────────────────────

    async def get_by_id(self, id: uuid.UUID) -> dict[str, Any]:
        customer = await self.repo.get_by_id(id)
        if not customer:
            raise NotFoundException("Customer not found")
        return _serialize_detail(customer)

    # ── Purchase history ───────────────────────────────────────────────────────

    async def get_receipts(
        self, customer_id: uuid.UUID, page: int = 1, page_size: int = 20
    ) -> dict[str, Any]:
        customer = await self.repo.get_by_id(customer_id)
        if not customer:
            raise NotFoundException("Customer not found")
        from app.services.receipt_service import ReceiptService  # avoid circular at module load
        return await ReceiptService(self.db).list(
            page=page, page_size=page_size, customer_id=customer_id
        )

    # ── Create ────────────────────────────────────────────────────────────────

    async def create(self, data: CustomerCreate) -> dict[str, Any]:
        existing = await self.repo.get_by_phone(data.phone)
        if existing:
            raise ConflictException(f"Phone '{data.phone}' already registered")

        customer = await self.repo.create(
            {
                "name": data.name,
                "phone": data.phone,
                "email": str(data.email) if data.email else None,
                "address": data.address,
                "customer_group": data.customer_group,
                "notes": data.notes,
                "is_guest": False,
            }
        )
        return _serialize_detail(customer)

    # ── Update ────────────────────────────────────────────────────────────────

    async def update(self, id: uuid.UUID, data: CustomerUpdate) -> dict[str, Any]:
        customer = await self.repo.get_by_id(id)
        if not customer:
            raise NotFoundException("Customer not found")

        update_data: dict[str, Any] = {}

        if data.name is not None:
            update_data["name"] = data.name
        if data.phone is not None:
            existing = await self.repo.get_by_phone(data.phone)
            if existing and existing.id != id:
                raise ConflictException(f"Phone '{data.phone}' already registered")
            update_data["phone"] = data.phone
        if data.email is not None:
            update_data["email"] = str(data.email)
        if data.address is not None:
            update_data["address"] = data.address
        if data.customer_group is not None:
            update_data["customer_group"] = data.customer_group
        if data.notes is not None:
            update_data["notes"] = data.notes

        updated = await self.repo.update(id, update_data)
        return _serialize_detail(updated)

    # ── Delete ────────────────────────────────────────────────────────────────

    async def soft_delete(self, id: uuid.UUID) -> None:
        customer = await self.repo.get_by_id(id)
        if not customer:
            raise NotFoundException("Customer not found")
        if customer.is_guest:
            raise BadRequestException("The Guest customer record cannot be deleted")
        await self.repo.soft_delete(id)

    # ── Loyalty ───────────────────────────────────────────────────────────────

    async def adjust_loyalty(self, id: uuid.UUID, data: LoyaltyAdjust) -> dict[str, Any]:
        """
        Manually adjust loyalty points (positive = add, negative = deduct).
        Points are clamped to >= 0.
        """
        customer = await self.repo.get_by_id(id)
        if not customer:
            raise NotFoundException("Customer not found")

        updated = await self.repo.adjust_loyalty(id, data.points)
        return {
            **_serialize_detail(updated),
            "loyalty_adjustment": data.points,
            "reason": data.reason,
        }

    # ── Guest customer ────────────────────────────────────────────────────────

    async def get_guest(self) -> dict[str, Any]:
        """Return the default walk-in Guest customer record."""
        guest = await self.repo.get_guest()
        if not guest:
            raise NotFoundException("Guest customer not found — run seed script")
        return _serialize_detail(guest)
