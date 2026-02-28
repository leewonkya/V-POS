from fastapi import APIRouter

from app.api.v1.auth import router as auth_router
from app.api.v1.categories import router as categories_router
from app.api.v1.customers import router as customers_router
from app.api.v1.inventory import router as inventory_router
from app.api.v1.products import router as products_router
from app.api.v1.suppliers import router as suppliers_router

router = APIRouter()
router.include_router(auth_router)
router.include_router(categories_router)
router.include_router(products_router)
router.include_router(suppliers_router)
router.include_router(customers_router)
router.include_router(inventory_router)

# Future modules — uncomment as you add them:
# from app.api.v1.receipts import router as receipts_router
