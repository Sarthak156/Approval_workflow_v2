from pydantic import BaseModel, Field


class OrgCreate(BaseModel):
    name: str = Field(min_length=2, max_length=200)
    slug: str = Field(min_length=2, max_length=200)
    # optional initial admin
    admin_user_id: str | None = None
    admin_password: str | None = None
    admin_full_name: str | None = None


class OrgResponse(BaseModel):
    id: int
    name: str
    slug: str

    class Config:
        orm_mode = True


class OrgInvite(BaseModel):
    user_id: str
    password: str
    full_name: str
    role: str
