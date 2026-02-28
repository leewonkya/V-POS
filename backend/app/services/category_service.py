"""
CategoryService — business logic for categories.

Tree building is done in Python (not recursive SQL) for simplicity.
"""

import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.product import Category, Product
from app.repositories.category_repo import CategoryRepository
from app.schemas.product import CategoryCreate, CategoryUpdate
from app.utils.exceptions import BadRequestException, ConflictException, NotFoundException


class CategoryService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.repo = CategoryRepository(db)

    # ── Tree ──────────────────────────────────────────────────────────────────

    async def get_tree(self) -> list[dict[str, Any]]:
        """
        Return all categories as a nested tree.
        Root categories (parent_id=None) are top-level nodes.
        """
        all_cats = await self.repo.get_all_with_children()
        cat_map = {str(c.id): self._serialize(c) for c in all_cats}

        # Link children into parents
        roots: list[dict] = []
        for cat in all_cats:
            node = cat_map[str(cat.id)]
            if cat.parent_id is None or str(cat.parent_id) not in cat_map:
                roots.append(node)
            else:
                cat_map[str(cat.parent_id)]["children"].append(node)

        return roots

    # ── CRUD ──────────────────────────────────────────────────────────────────

    async def create(self, data: CategoryCreate) -> dict[str, Any]:
        parent_id: uuid.UUID | None = None
        if data.parent_id:
            parent_id = uuid.UUID(data.parent_id)
            parent = await self.repo.get_by_id(parent_id)
            if not parent:
                raise NotFoundException("Parent category not found")

        cat = await self.repo.create(
            {
                "name": data.name,
                "description": data.description,
                "parent_id": parent_id,
            }
        )
        return self._serialize(cat)

    async def update(self, id: uuid.UUID, data: CategoryUpdate) -> dict[str, Any]:
        cat = await self.repo.get_by_id(id)
        if not cat:
            raise NotFoundException("Category not found")

        update_data: dict[str, Any] = {}
        if data.name is not None:
            update_data["name"] = data.name
        if data.description is not None:
            update_data["description"] = data.description
        if "parent_id" in data.model_fields_set:
            if data.parent_id:
                parent_id = uuid.UUID(data.parent_id)
                if parent_id == id:
                    raise BadRequestException("A category cannot be its own parent")
                parent = await self.repo.get_by_id(parent_id)
                if not parent:
                    raise NotFoundException("Parent category not found")
                update_data["parent_id"] = parent_id
            else:
                update_data["parent_id"] = None

        updated = await self.repo.update(id, update_data)
        return self._serialize(updated)

    async def soft_delete(self, id: uuid.UUID) -> None:
        """
        Soft-delete the category.
        Products under this category have their category_id set to NULL
        (not deleted, just unlinked).
        """
        cat = await self.repo.get_by_id(id)
        if not cat:
            raise NotFoundException("Category not found")

        # Nullify products' category_id
        await self.db.execute(
            update(Product)
            .where(Product.category_id == id, Product.is_deleted.is_(False))
            .values(category_id=None, updated_at=datetime.now(timezone.utc))
        )

        await self.repo.soft_delete(id)

    async def get_by_id(self, id: uuid.UUID) -> dict[str, Any]:
        cat = await self.repo.get_with_children(id)
        if not cat:
            raise NotFoundException("Category not found")
        return self._serialize(cat)

    # ── Serializer ────────────────────────────────────────────────────────────

    @staticmethod
    def _serialize(cat: Category) -> dict[str, Any]:
        return {
            "id": str(cat.id),
            "name": cat.name,
            "description": cat.description,
            "parent_id": str(cat.parent_id) if cat.parent_id else None,
            "children": [],  # populated by get_tree()
            "created_at": cat.created_at.isoformat(),
        }
