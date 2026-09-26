from pydantic import BaseModel, ConfigDict

class Token(BaseModel):
    access_token: str
    token_type: str

class UserRegisterRequest(BaseModel):
    username: str
    password: str
    email: str | None = None
    full_name: str | None = None

class UserUpdateRequest(BaseModel):
    email: str | None = None
    full_name: str | None = None

class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str

class UserResponse(BaseModel):
    id: str
    username: str
    first_name: str
    last_name: str
    email: str
    
    model_config = ConfigDict(from_attributes=True)
