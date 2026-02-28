"""
FastAPI dependency factories for authentication and authorization.

Usage:
    # Require authenticated user
    user = Depends(get_current_user)

    # Require specific permission(s)
    user = Depends(require_permission("products:read"))
    user = Depends(require_permission("products:read", "products:write"))

    # Require a role
    user = Depends(require_role("ADMIN"))
"""

import uuid
from typing import Callable

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import get_db
from app.core.security import verify_token
from app.models.user import Role, User
from app.utils.exceptions import ForbiddenException, UnauthorizedException

security = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    Resolve the current authenticated user from the Bearer token.
    Eagerly loads role and permissions so they're usable without extra queries.
    """
    try:
        payload = verify_token(credentials.credentials)
    except ValueError:
        raise UnauthorizedException("Invalid or expired access token")

    if payload.get("type") != "access":
        raise UnauthorizedException("Token type must be 'access'")

    user_id_str: str | None = payload.get("sub")
    if not user_id_str:
        raise UnauthorizedException("Token missing subject")

    try:
        user_id = uuid.UUID(user_id_str)
    except ValueError:
        raise UnauthorizedException("Invalid user ID in token")

    result = await db.execute(
        select(User)
        .options(selectinload(User.role).selectinload(Role.permissions))
        .where(User.id == user_id, User.is_deleted.is_(False))
    )
    user = result.scalar_one_or_none()

    if not user or not user.is_active:
        raise UnauthorizedException("User not found or deactivated")

    return user


def require_permission(*permissions: str) -> Callable:
    """
    Dependency factory — checks that the current user holds ALL listed permissions.

    Example:
        @router.get("/products")
        async def list_products(user = Depends(require_permission("products:read"))):
            ...
    """

    async def _check(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role is None:
            raise ForbiddenException("User has no role assigned")

        user_perms = {p.name for p in current_user.role.permissions}
        missing = [p for p in permissions if p not in user_perms]
        if missing:
            raise ForbiddenException(f"Missing permissions: {', '.join(missing)}")

        return current_user

    return _check


def require_role(*roles: str) -> Callable:
    """
    Dependency factory — checks that the current user has one of the listed roles.

    Example:
        @router.post("/users")
        async def create_user(user = Depends(require_role("ADMIN"))):
            ...
    """

    async def _check(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role is None or current_user.role.name not in roles:
            raise ForbiddenException(f"Required role: {' | '.join(roles)}")
        return current_user

    return _check
