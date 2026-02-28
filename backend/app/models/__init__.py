"""
Import all models here so SQLAlchemy/Alembic sees them when generating migrations.
"""

from app.models.base import Base, BaseModel
from app.models.customer import Customer
from app.models.inventory import Inventory, StockAdjustment
from app.models.product import Category, Product
from app.models.receipt import PaymentTransaction, Receipt, ReceiptItem
from app.models.supplier import ProductSupplier, Supplier
from app.models.user import Permission, RefreshToken, Role, User, role_permissions

__all__ = [
    "Base",
    "BaseModel",
    "Permission",
    "Role",
    "User",
    "RefreshToken",
    "role_permissions",
    "Category",
    "Product",
    "Supplier",
    "ProductSupplier",
    "Customer",
    "Inventory",
    "StockAdjustment",
    "Receipt",
    "ReceiptItem",
    "PaymentTransaction",
]
