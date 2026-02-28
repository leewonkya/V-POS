from fastapi import APIRouter, Depends, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.database import get_db
from app.core.dependencies import get_current_user, require_role
from app.models.user import User
from app.schemas.auth import (
    ChangePasswordRequest,
    LoginRequest,
    RefreshRequest,
    RegisterRequest,
    UpdateProfileRequest,
)
from app.services.auth_service import AuthService
from app.utils.responses import success_response

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/login", status_code=status.HTTP_200_OK)
async def login(request: LoginRequest, db: AsyncSession = Depends(get_db)):
    """Authenticate with username/email + password. Returns access & refresh tokens."""
    service = AuthService(db)
    tokens = await service.login(request)
    return success_response(tokens.model_dump(), "Login successful")


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    request: RegisterRequest,
    db: AsyncSession = Depends(get_db),
    _: User = Depends(require_role("ADMIN")),
):
    """Register a new user (ADMIN only)."""
    service = AuthService(db)
    user = await service.register(request)
    return success_response(AuthService._serialize_user(user), "User registered successfully")


@router.post("/refresh", status_code=status.HTTP_200_OK)
async def refresh(request: RefreshRequest, db: AsyncSession = Depends(get_db)):
    """Exchange a refresh token for a new token pair."""
    service = AuthService(db)
    tokens = await service.refresh_tokens(request.refresh_token)
    return success_response(tokens.model_dump(), "Token refreshed")


@router.post("/logout", status_code=status.HTTP_200_OK)
async def logout(request: RefreshRequest, db: AsyncSession = Depends(get_db)):
    """Revoke the given refresh token."""
    service = AuthService(db)
    await service.logout(request.refresh_token)
    return success_response(None, "Logged out successfully")


@router.get("/me", status_code=status.HTTP_200_OK)
async def get_me(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Get the currently authenticated user's profile."""
    service = AuthService(db)
    data = await service.get_me(current_user)
    return success_response(data, "Profile retrieved")


@router.patch("/me", status_code=status.HTTP_200_OK)
async def update_me(
    request: UpdateProfileRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Update the current user's profile (full_name, email)."""
    service = AuthService(db)
    data = await service.update_profile(current_user, request)
    return success_response(data, "Profile updated")


@router.patch("/me/password", status_code=status.HTTP_200_OK)
async def change_password(
    request: ChangePasswordRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """Change the current user's password. All sessions will be invalidated."""
    service = AuthService(db)
    await service.change_password(current_user, request)
    return success_response(None, "Password changed. Please log in again.")
