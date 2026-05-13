from fastapi import APIRouter, Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.core.security import hash_password, create_access_token
from app.db.session import get_db
from app.models.organization import Organization
from app.models.user import User
from app.schemas.org import OrgCreate, OrgResponse, OrgInvite
from app.api.dependencies import get_current_user, require_roles
from app.models.enums import UserRole

router = APIRouter()


@router.post("/orgs", response_model=OrgResponse)
def create_org(payload: OrgCreate, db: Session = Depends(get_db)) -> Organization:
    existing = db.query(Organization).filter(Organization.slug == payload.slug).first()
    if existing:
        raise HTTPException(status_code=400, detail="Organization slug already exists")

    org = Organization(name=payload.name, slug=payload.slug)
    db.add(org)
    db.commit()
    db.refresh(org)
    # optionally create initial admin user for this organization
    if payload.admin_user_id and payload.admin_password and payload.admin_full_name:
        from app.core.security import hash_password

        existing_user = db.query(User).filter(User.user_id == payload.admin_user_id).first()
        if existing_user:
            raise HTTPException(status_code=400, detail="Admin user ID already exists")

        admin = User(
            user_id=payload.admin_user_id,
            password=hash_password(payload.admin_password),
            full_name=payload.admin_full_name,
            role=UserRole.ADMIN,
            organization_id=org.id,
        )
        db.add(admin)
        db.commit()
    return org


@router.post("/orgs/{org_id}/invite")
def invite_user(
    org_id: int,
    payload: OrgInvite,
    current_user: User = Depends(require_roles(UserRole.ADMIN)),
    db: Session = Depends(get_db),
) -> dict:
    org = db.query(Organization).filter(Organization.id == org_id).first()
    if not org:
        raise HTTPException(status_code=404, detail="Organization not found")

    # Only allow inviting into the same org as the admin
    if current_user.organization_id != org.id:
        raise HTTPException(status_code=403, detail="Cannot invite users to another organization")

    existing = db.query(User).filter(User.user_id == payload.user_id).first()
    if existing:
        raise HTTPException(status_code=400, detail="User ID already exists")

    user = User(
        user_id=payload.user_id,
        password=hash_password(payload.password),
        full_name=payload.full_name,
        role=payload.role,
        organization_id=org.id,
    )
    db.add(user)
    db.commit()
    return {"message": "User invited/created"}
