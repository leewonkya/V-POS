"""
Seed script — creates default roles, permissions, and the admin user.

Run:
    docker compose exec backend python seeds/seed_admin.py
    # or locally:
    poetry run python seeds/seed_admin.py

Admin credentials:
    username : admin
    email    : admin@minipos.com
    password : 123456  ← change after first login via PATCH /api/v1/auth/me/password
"""

import asyncio
import sys
from datetime import datetime, timezone
from pathlib import Path

# Make sure the app package is importable when run from inside backend/
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.core.security import hash_password
from app.models.base import Base  # noqa: F401
from app.models.customer import Customer  # noqa: F401
from app.models.unit import Unit  # noqa: F401
from app.models.user import Permission, RefreshToken, Role, User, role_permissions  # noqa: F401

# ── Permission catalogue ──────────────────────────────────────────────────────

ALL_PERMISSIONS: list[dict] = [
    # Users
    {"feature": "users", "action": "read",   "name": "users:read",   "description": "View users"},
    {"feature": "users", "action": "write",  "name": "users:write",  "description": "Create/update users"},
    {"feature": "users", "action": "delete", "name": "users:delete", "description": "Delete users"},
    # Products
    {"feature": "products", "action": "read",   "name": "products:read",   "description": "View products"},
    {"feature": "products", "action": "write",  "name": "products:write",  "description": "Create/update products"},
    {"feature": "products", "action": "delete", "name": "products:delete", "description": "Delete products"},
    # Categories
    {"feature": "categories", "action": "read",   "name": "categories:read",   "description": "View categories"},
    {"feature": "categories", "action": "write",  "name": "categories:write",  "description": "Create/update categories"},
    {"feature": "categories", "action": "delete", "name": "categories:delete", "description": "Delete categories"},
    # Suppliers
    {"feature": "suppliers", "action": "read",   "name": "suppliers:read",   "description": "View suppliers"},
    {"feature": "suppliers", "action": "write",  "name": "suppliers:write",  "description": "Create/update suppliers"},
    {"feature": "suppliers", "action": "delete", "name": "suppliers:delete", "description": "Delete suppliers"},
    # Customers
    {"feature": "customers", "action": "read",   "name": "customers:read",   "description": "View customers"},
    {"feature": "customers", "action": "write",  "name": "customers:write",  "description": "Create/update customers"},
    {"feature": "customers", "action": "delete", "name": "customers:delete", "description": "Delete customers"},
    # Inventory
    {"feature": "inventory", "action": "read",  "name": "inventory:read",  "description": "View inventory"},
    {"feature": "inventory", "action": "write", "name": "inventory:write", "description": "Adjust inventory"},
    # Receipts
    {"feature": "receipts", "action": "read",   "name": "receipts:read",   "description": "View receipts"},
    {"feature": "receipts", "action": "write",  "name": "receipts:write",  "description": "Create receipts"},
    {"feature": "receipts", "action": "refund", "name": "receipts:refund", "description": "Process refunds"},
    # Reports
    {"feature": "reports", "action": "read", "name": "reports:read", "description": "View reports"},
    # Units
    {"feature": "units", "action": "read",  "name": "units:read",  "description": "View unit catalog"},
    {"feature": "units", "action": "write", "name": "units:write", "description": "Create/update/delete units"},
]

# Subset of permissions granted to STAFF
STAFF_PERMISSIONS: set[str] = {
    "products:read",
    "categories:read",
    "suppliers:read",
    "customers:read",
    "customers:write",
    "inventory:read",
    "receipts:read",
    "receipts:write",
    "units:read",
}

DEFAULT_UNITS: list[dict] = [
    {"name": "PCS",   "description": "Piece — individual item"},
    {"name": "KG",    "description": "Kilogram"},
    {"name": "BOX",   "description": "Box"},
    {"name": "LITER", "description": "Litre"},
    {"name": "METER", "description": "Metre"},
    {"name": "PACK",  "description": "Pack / packet"},
    {"name": "DOZEN", "description": "Dozen (12 pieces)"},
    {"name": "SET",   "description": "Set"},
]


# ── Seed logic ────────────────────────────────────────────────────────────────

async def seed() -> None:
    engine = create_async_engine(settings.DATABASE_URL, echo=False)
    SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

    async with SessionLocal() as session:
        async with session.begin():
            # ── Check if already seeded ────────────────────────────────────
            result = await session.execute(select(User).where(User.username == "admin"))
            if result.scalar_one_or_none():
                print("⚠️  Seed already applied (admin user exists). Skipping.")
                return

            now = datetime.now(timezone.utc)

            # ── Create permissions ─────────────────────────────────────────
            perm_map: dict[str, Permission] = {}
            for p_data in ALL_PERMISSIONS:
                perm = Permission(
                    name=p_data["name"],
                    feature=p_data["feature"],
                    action=p_data["action"],
                    description=p_data["description"],
                    created_at=now,
                    updated_at=now,
                )
                session.add(perm)
                perm_map[p_data["name"]] = perm
            await session.flush()

            # ── Create ADMIN role (all permissions) ────────────────────────
            admin_role = Role(
                name="ADMIN",
                description="Administrator — full system access",
                created_at=now,
                updated_at=now,
            )
            session.add(admin_role)
            await session.flush()
            admin_role.permissions = list(perm_map.values())

            # ── Create STAFF role (limited permissions) ────────────────────
            staff_role = Role(
                name="STAFF",
                description="Staff — limited operational access",
                created_at=now,
                updated_at=now,
            )
            session.add(staff_role)
            await session.flush()
            staff_role.permissions = [
                perm_map[name] for name in STAFF_PERMISSIONS if name in perm_map
            ]

            # ── Create admin user ──────────────────────────────────────────
            admin_user = User(
                email="admin@minipos.com",
                username="admin",
                password_hash=hash_password("123456"),
                full_name="System Administrator",
                role_id=admin_role.id,
                is_active=True,
                created_at=now,
                updated_at=now,
            )
            session.add(admin_user)
            await session.flush()

            # ── Create Guest customer ──────────────────────────────────────
            guest = Customer(
                name="Guest",
                phone="0000000000",
                customer_group="REGULAR",
                loyalty_points=0,
                total_spent=0,
                is_guest=True,
                created_at=now,
                updated_at=now,
            )
            session.add(guest)
            await session.flush()

            # ── Seed default units ─────────────────────────────────────────
            for u_data in DEFAULT_UNITS:
                unit = Unit(
                    name=u_data["name"],
                    description=u_data["description"],
                    is_active=True,
                    created_at=now,
                    updated_at=now,
                )
                session.add(unit)
            await session.flush()

        print("✅ Seed completed successfully!")
        print("   Role    : ADMIN")
        print("   Username: admin")
        print("   Email   : admin@minipos.com")
        print("   Password: 123456  ← please change after first login")
        print("   Guest   : Customer 'Guest' (phone: 0000000000) created for walk-in sales")
        print("   Units   : PCS, KG, BOX, LITER, METER, PACK, DOZEN, SET")

    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(seed())
