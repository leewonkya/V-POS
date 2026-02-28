from typing import Optional

from fastapi import Query


class PaginationParams:
    """
    Reusable FastAPI dependency for pagination + search query params.

    Usage:
        @router.get("/products")
        async def list_products(params: PaginationParams = Depends()):
            ...
    """

    def __init__(
        self,
        page: int = Query(default=1, ge=1, description="Page number (1-based)"),
        page_size: int = Query(default=20, ge=1, le=100, description="Items per page"),
        search: Optional[str] = Query(default=None, description="Search keyword"),
        sort_by: Optional[str] = Query(default="created_at", description="Sort field"),
        order: Optional[str] = Query(default="desc", pattern="^(asc|desc)$"),
    ) -> None:
        self.page = page
        self.page_size = page_size
        self.search = search
        self.sort_by = sort_by
        self.order = order

    @property
    def offset(self) -> int:
        return (self.page - 1) * self.page_size
