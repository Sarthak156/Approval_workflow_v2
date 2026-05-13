from pydantic import BaseModel

from app.models.enums import UserRole


class LoginRequest(BaseModel):
    user_id: str
    password: str
    org_slug: str | None = None


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user_id: str
    full_name: str
    role: UserRole
