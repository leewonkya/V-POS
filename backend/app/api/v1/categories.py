import uuid

from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import require_permission
from app.models.user import User
from app.schemas.product import CategoryCreate, CategoryUpdate
from app.services.category_service import CategoryService
from app.utils.responses import success_response

router = APIRouter(prefix="/categories", tags=["Categories"])


@router.get("", status_code=status.HTTP_200_OK)
async def list_categories(
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("categories:read")),
):
    """Return all categories as a nested tree (root → children)."""
    svc = CategoryService(db)
    tree = await svc.get_tree()
    return success_response(tree, "Categories retrieved")


@router.get("/{id}", status_code=status.HTTP_200_OK)
async def get_category(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("categories:read")),
):
    """Return a single category with its immediate children."""
    svc = CategoryService(db)
    data = await svc.get_by_id(id)
    return success_response(data, "Category retrieved")


@router.post("", status_code=status.HTTP_201_CREATED)
async def create_category(
    body: CategoryCreate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("categories:write")),
):
    """Create a new category. Set parent_id to create a sub-category."""
    svc = CategoryService(db)
    data = await svc.create(body)
    return success_response(data, "Category created", status_code=201)


@router.patch("/{id}", status_code=status.HTTP_200_OK)
async def update_category(
    id: uuid.UUID,
    body: CategoryUpdate,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("categories:write")),
):
    """Update a category's name, description, or parent."""
    svc = CategoryService(db)
    data = await svc.update(id, body)
    return success_response(data, "Category updated")


@router.delete("/{id}", status_code=status.HTTP_200_OK)
async def delete_category(
    id: uuid.UUID,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_permission("categories:delete")),
):
    """
    Soft-delete a category.
    Products under this category are NOT deleted — their category_id is set to NULL.
    """
    svc = CategoryService(db)
    await svc.soft_delete(id)
    return success_response(None, "Category deleted")
