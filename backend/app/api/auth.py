
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import create_access_token, verify_password
from app.db.session import get_db
from app.models.user import User
from app.models.organization import Organization
from app.schemas.auth import LoginRequest, TokenResponse

router = APIRouter()


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)) -> TokenResponse:
    user = db.query(User).filter(User.user_id == payload.user_id).first()
    if not user or not verify_password(payload.password, user.password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid user ID or password.",
        )

    # if org_slug provided, validate user belongs to the org
    if payload.org_slug:
        org = db.query(Organization).filter(Organization.slug == payload.org_slug).first()
        if not org or user.organization_id != org.id:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid organization for this user.",
            )

    access = create_access_token(user.user_id, org=payload.org_slug)
    return TokenResponse(
        access_token=access,
        user_id=user.user_id,
        full_name=user.full_name,
        role=user.role,
    )


@router.post("/logout")
def logout() -> dict[str, str]:
    return {"message": "Logout successful. Discard the token on the client."}
