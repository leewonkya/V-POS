"""Helpers to produce consistent API response envelopes."""

from typing import Any


def success_response(
    data: Any,
    message: str = "Success",
    status_code: int = 200,
) -> dict:
    """Single-object response envelope."""
    return {"data": data, "message": message, "status_code": status_code}


def paginated_response(
    data: list,
    total: int,
    page: int,
    page_size: int,
    message: str = "Success",
) -> dict:
    """Paginated list response envelope."""
    total_pages = max(1, (total + page_size - 1) // page_size)
    return {
        "data": data,
        "pagination": {
            "page": page,
            "page_size": page_size,
            "total": total,
            "total_pages": total_pages,
        },
        "message": message,
    }
