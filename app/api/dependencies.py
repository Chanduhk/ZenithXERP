"""
ZenithX ERP — API Dependencies
"""

from typing import Annotated
from fastapi import Request, Depends, HTTPException, Header, status
from fastapi.security import OAuth2PasswordBearer
import jwt
from datetime import datetime, timedelta, timezone

from app.core.di_container import DIContainer
from app.repositories.api_user_repository import ApiUserRepository
from app.models.api_user import ApiUser

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="api/v1/auth/token")

def get_container(request: Request) -> DIContainer:
    """Extract the DIContainer initialized in lifespan."""
    container = getattr(request.app.state, "container", None)
    if not container:
        raise HTTPException(status_code=500, detail="DI Container not initialized")
    return container

def get_current_api_user(
    token: Annotated[str, Depends(oauth2_scheme)],
    container: Annotated[DIContainer, Depends(get_container)]
) -> ApiUser:
    """Validate JWT token and return the ApiUser model."""
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        from app.config.app_config import AppConfig
        settings = AppConfig.get_instance().settings
        payload = jwt.decode(token, settings.JWT_SECRET, algorithms=[settings.JWT_ALGORITHM])
        user_id_str: str = payload.get("sub")
        if user_id_str is None:
            raise credentials_exception
    except (jwt.InvalidTokenError, ValueError, TypeError) as e:
        print("JWT Decode Error:", e)
        raise credentials_exception
        
    api_user_repo = container.resolve(ApiUserRepository)
    user = api_user_repo.get_by_id(user_id_str)
    if user is None or not user.is_active:
        print("User not found or inactive:", user_id_str, "User:", user)
        raise credentials_exception
        
    return user

# Alias for backwards/convenience compatibility
get_current_user = get_current_api_user

def get_company_context(
    x_company_id: Annotated[str, Header()],
    api_user: Annotated[ApiUser, Depends(get_current_api_user)],
    container: Annotated[DIContainer, Depends(get_container)]
) -> str:
    """Ensure the API user has access to the requested company."""
    api_user_repo = container.resolve(ApiUserRepository)
    companies = api_user_repo.get_authorized_companies(api_user.id)
    
    if not any(c.id == x_company_id for c in companies):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User does not have access to this company"
        )
        
    return x_company_id

def create_access_token(data: dict, expires_delta: timedelta | None = None):
    from app.config.app_config import AppConfig
    settings = AppConfig.get_instance().settings
    
    to_encode = data.copy()
    if expires_delta:
        expire = datetime.now(timezone.utc) + expires_delta
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.JWT_EXPIRY_MINUTES)
    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, settings.JWT_SECRET, algorithm=settings.JWT_ALGORITHM)
    return encoded_jwt
