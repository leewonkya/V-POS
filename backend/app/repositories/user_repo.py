import uuid
from datetime import datetime, timezone
from typing import Optional

from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.user import RefreshToken, Role, User
from app.repositories.base import BaseRepository


class UserRepository(BaseRepository[User]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(User, db)

    # ── Lookups ───────────────────────────────────────────────────────────────

    async def get_by_email(self, email: str) -> Optional[User]:
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.role).selectinload(Role.permissions))
            .where(User.email == email, User.is_deleted.is_(False))
        )
        return result.scalar_one_or_none()

    async def get_by_username(self, username: str) -> Optional[User]:
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.role).selectinload(Role.permissions))
            .where(User.username == username, User.is_deleted.is_(False))
        )
        return result.scalar_one_or_none()

    async def get_by_email_or_username(self, login: str) -> Optional[User]:
        """Used for login — accepts either email or username."""
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.role).selectinload(Role.permissions))
            .where(
                or_(User.email == login, User.username == login),
                User.is_deleted.is_(False),
            )
        )
        return result.scalar_one_or_none()

    async def get_with_role(self, id: uuid.UUID) -> Optional[User]:
        """Fetch user with role + permissions eagerly loaded."""
        result = await self.db.execute(
            select(User)
            .options(selectinload(User.role).selectinload(Role.permissions))
            .where(User.id == id, User.is_deleted.is_(False))
        )
        return result.scalar_one_or_none()

    # ── Updates ───────────────────────────────────────────────────────────────

    async def update_last_login(self, user_id: uuid.UUID) -> None:
        user = await self.get_by_id(user_id)
        if user:
            user.last_login = datetime.now(timezone.utc)
            await self.db.flush()

    # ── Refresh tokens ────────────────────────────────────────────────────────

    async def save_refresh_token(
        self, user_id: uuid.UUID, token: str, expires_at: datetime
    ) -> RefreshToken:
        rt = RefreshToken(user_id=user_id, token=token, expires_at=expires_at)
        self.db.add(rt)
        await self.db.flush()
        return rt

    async def get_refresh_token(self, token: str) -> Optional[RefreshToken]:
        result = await self.db.execute(
            select(RefreshToken).where(RefreshToken.token == token)
        )
        return result.scalar_one_or_none()

    async def revoke_refresh_token(self, token: str) -> bool:
        rt = await self.get_refresh_token(token)
        if not rt:
            return False
        rt.is_revoked = True
        await self.db.flush()
        return True

    async def revoke_all_user_tokens(self, user_id: uuid.UUID) -> None:
        result = await self.db.execute(
            select(RefreshToken).where(
                RefreshToken.user_id == user_id,
                RefreshToken.is_revoked.is_(False),
            )
        )
        for token in result.scalars().all():
            token.is_revoked = True
        await self.db.flush()


class RoleRepository(BaseRepository[Role]):
    def __init__(self, db: AsyncSession) -> None:
        super().__init__(Role, db)

    async def get_by_name(self, name: str) -> Optional[Role]:
        result = await self.db.execute(
            select(Role)
            .options(selectinload(Role.permissions))
            .where(Role.name == name, Role.is_deleted.is_(False))
        )
        return result.scalar_one_or_none()

    async def get_with_permissions(self, id: uuid.UUID) -> Optional[Role]:
        result = await self.db.execute(
            select(Role)
            .options(selectinload(Role.permissions))
            .where(Role.id == id, Role.is_deleted.is_(False))
        )
        return result.scalar_one_or_none()
