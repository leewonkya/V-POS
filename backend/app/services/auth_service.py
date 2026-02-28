"""
AuthService — business logic for authentication and user management.
"""

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.core.security import create_access_token, create_refresh_token, hash_password, verify_password, verify_token
from app.models.user import User
from app.repositories.user_repo import RoleRepository, UserRepository
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    RegisterRequest,
    TokenResponse,
    UpdateProfileRequest,
)
from app.utils.exceptions import (
    BadRequestException,
    ConflictException,
    NotFoundException,
    UnauthorizedException,
)


class AuthService:
    def __init__(self, db: AsyncSession) -> None:
        self.db = db
        self.user_repo = UserRepository(db)
        self.role_repo = RoleRepository(db)

    # ── Login ─────────────────────────────────────────────────────────────────

    async def login(self, request: LoginRequest) -> TokenResponse:
        """Authenticate with email or username + password; return token pair."""
        user = await self.user_repo.get_by_email_or_username(request.username)

        if not user or not verify_password(request.password, user.password_hash):
            raise UnauthorizedException("Invalid credentials")

        if not user.is_active:
            raise UnauthorizedException("Account is deactivated")

        access_token = create_access_token(
            {"sub": str(user.id), "role": user.role.name if user.role else None}
        )
        refresh_token = create_refresh_token({"sub": str(user.id)})

        expires_at = datetime.now(timezone.utc) + timedelta(
            days=settings.REFRESH_TOKEN_EXPIRE_DAYS
        )
        await self.user_repo.save_refresh_token(user.id, refresh_token, expires_at)
        await self.user_repo.update_last_login(user.id)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token,
            user=self._serialize_user(user),
        )

    # ── Register ──────────────────────────────────────────────────────────────

    async def register(self, request: RegisterRequest) -> User:
        """Create a new user (admin-only endpoint)."""
        if await self.user_repo.exists(email=request.email):
            raise ConflictException("Email already registered")
        if await self.user_repo.exists(username=request.username):
            raise ConflictException("Username already taken")

        # Resolve role
        if request.role_id:
            role = await self.role_repo.get_by_id(uuid.UUID(request.role_id))
            if not role:
                raise NotFoundException("Role not found")
        else:
            role = await self.role_repo.get_by_name("STAFF")

        user = await self.user_repo.create(
            {
                "email": request.email,
                "username": request.username,
                "password_hash": hash_password(request.password),
                "full_name": request.full_name,
                "role_id": role.id if role else None,
            }
        )
        return user

    # ── Refresh ───────────────────────────────────────────────────────────────

    async def refresh_tokens(self, refresh_token: str) -> TokenResponse:
        """Exchange a valid refresh token for a new token pair (token rotation)."""
        try:
            payload = verify_token(refresh_token)
        except ValueError:
            raise UnauthorizedException("Invalid refresh token")

        if payload.get("type") != "refresh":
            raise UnauthorizedException("Token type must be 'refresh'")

        stored = await self.user_repo.get_refresh_token(refresh_token)
        if not stored or stored.is_revoked:
            raise UnauthorizedException("Refresh token is revoked or not found")

        if stored.expires_at < datetime.now(timezone.utc):
            raise UnauthorizedException("Refresh token expired")

        user_id = uuid.UUID(payload["sub"])
        user = await self.user_repo.get_with_role(user_id)
        if not user or not user.is_active:
            raise UnauthorizedException("User not found or inactive")

        # Token rotation — revoke old, issue new
        await self.user_repo.revoke_refresh_token(refresh_token)

        new_access = create_access_token(
            {"sub": str(user.id), "role": user.role.name if user.role else None}
        )
        new_refresh = create_refresh_token({"sub": str(user.id)})

        expires_at = datetime.now(timezone.utc) + timedelta(
            days=settings.REFRESH_TOKEN_EXPIRE_DAYS
        )
        await self.user_repo.save_refresh_token(user.id, new_refresh, expires_at)

        return TokenResponse(
            access_token=new_access,
            refresh_token=new_refresh,
            user=self._serialize_user(user),
        )

    # ── Logout ────────────────────────────────────────────────────────────────

    async def logout(self, refresh_token: str) -> None:
        """Revoke the given refresh token."""
        await self.user_repo.revoke_refresh_token(refresh_token)

    # ── Profile ───────────────────────────────────────────────────────────────

    async def get_me(self, user: User) -> dict[str, Any]:
        return self._serialize_user(user)

    async def update_profile(self, user: User, request: UpdateProfileRequest) -> dict[str, Any]:
        data = request.model_dump(exclude_none=True)
        if "email" in data:
            existing = await self.user_repo.get_by_email(data["email"])
            if existing and existing.id != user.id:
                raise ConflictException("Email already in use")

        updated = await self.user_repo.update(user.id, data)
        # Reload with role for serialization
        refreshed = await self.user_repo.get_with_role(user.id)
        return self._serialize_user(refreshed or updated)

    async def change_password(self, user: User, request: ChangePasswordRequest) -> None:
        """Verify current password, set new password, revoke all tokens."""
        if not verify_password(request.current_password, user.password_hash):
            raise BadRequestException("Current password is incorrect")
        await self.user_repo.update(user.id, {"password_hash": hash_password(request.new_password)})
        await self.user_repo.revoke_all_user_tokens(user.id)

    # ── Serializer ────────────────────────────────────────────────────────────

    @staticmethod
    def _serialize_user(user: User | None) -> dict[str, Any] | None:
        if user is None:
            return None
        role_data = None
        if user.role:
            role_data = {
                "id": str(user.role.id),
                "name": user.role.name,
                "permissions": [p.name for p in (user.role.permissions or [])],
            }
        return {
            "id": str(user.id),
            "email": user.email,
            "username": user.username,
            "full_name": user.full_name,
            "is_active": user.is_active,
            "role": role_data,
            "last_login": user.last_login.isoformat() if user.last_login else None,
            "created_at": user.created_at.isoformat(),
        }
