from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.categories import router as categories_router
from app.api.v1.customers import router as customers_router
from app.api.v1.inventory import router as inventory_router
from app.api.v1.products import router as products_router
from app.api.v1.receipts import router as receipts_router
from app.api.v1.suppliers import router as suppliers_router
from app.api.v1.units import router as units_router
from app.api.v1.variant_types import router as variant_types_router

router = APIRouter()
router.include_router(auth_router)
router.include_router(categories_router)
router.include_router(products_router)
router.include_router(suppliers_router)
router.include_router(customers_router)
router.include_router(inventory_router)
router.include_router(receipts_router)
router.include_router(units_router)
router.include_router(variant_types_router)
