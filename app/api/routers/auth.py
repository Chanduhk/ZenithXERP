from typing import Annotated
from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session

from app.api.dependencies import (
    get_container,
    create_access_token,
    get_current_api_user
)
from app.api.schemas.auth import (
    Token,
    UserRegisterRequest,
    UserUpdateRequest,
    ChangePasswordRequest
)
from app.core.di_container import DIContainer
from app.core.providers.api_auth_provider import ApiAuthProvider
from app.models.api_user import ApiUser
from app.repositories.api_user_repository import ApiUserRepository
from app.config.settings import AppSettings
from app.utils.crypto import hash_password, verify_password
from pydantic import BaseModel, ConfigDict

router = APIRouter(tags=["Authentication"])

class ApiUserResponse(BaseModel):
    id: str
    username: str
    email: str | None = None
    full_name: str | None = None
    is_active: bool

    model_config = ConfigDict(from_attributes=True)

@router.post("/register", response_model=ApiUserResponse, status_code=status.HTTP_201_CREATED)
def register_user(
    request: UserRegisterRequest,
    container: Annotated[DIContainer, Depends(get_container)]
):
    """Register a new API user."""
    db: Session = container.resolve(Session)
    user_repo = ApiUserRepository(db)

    if user_repo.find_by_username(request.username):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already registered"
        )

    if request.email and user_repo.find_by_email(request.email):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    hashed_password = hash_password(request.password)
    new_user = ApiUser(
        username=request.username,
        email=request.email,
        full_name=request.full_name,
        password_hash=hashed_password,
        is_active=True
    )

    user_repo.create(new_user)
    return new_user

@router.post("/token", response_model=Token)
def login_for_access_token(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    container: Annotated[DIContainer, Depends(get_container)]
):
    auth_provider = container.resolve(ApiAuthProvider)

    if not auth_provider.authenticate(form_data.username, form_data.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    claims = auth_provider.get_user_claims(form_data.username)

    settings = AppSettings.load()
    access_token_expires = timedelta(minutes=settings.JWT_EXPIRY_MINUTES)
    access_token = create_access_token(
        data=claims, expires_delta=access_token_expires
    )

    return {"access_token": access_token, "token_type": "bearer"}

@router.get("/me", response_model=ApiUserResponse)
def read_users_me(
    current_user: Annotated[ApiUser, Depends(get_current_api_user)]
):
    """Get the currently authenticated API user."""
    return current_user

@router.put("/profile", response_model=ApiUserResponse)
def update_profile(
    request: UserUpdateRequest,
    current_user: Annotated[ApiUser, Depends(get_current_api_user)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """Update user profile information."""
    db: Session = container.resolve(Session)
    user_repo = ApiUserRepository(db)

    if request.email is not None:
        current_user.email = request.email
    if request.full_name is not None:
        current_user.full_name = request.full_name

    user_repo.update(current_user)
    return current_user

@router.put("/password")
def change_password(
    request: ChangePasswordRequest,
    current_user: Annotated[ApiUser, Depends(get_current_api_user)],
    container: Annotated[DIContainer, Depends(get_container)]
):
    """Change user password."""
    if not verify_password(request.old_password, current_user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Incorrect old password"
        )

    db: Session = container.resolve(Session)
    user_repo = ApiUserRepository(db)

    current_user.password_hash = hash_password(request.new_password)
    user_repo.update(current_user)

    return {"message": "Password updated successfully"}
