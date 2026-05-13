from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, require_roles
from app.core.security import hash_password
from app.db.session import get_db
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.user import UserCreate, UserResponse, UserUpdate

router = APIRouter()


@router.post("/bootstrap", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def bootstrap_first_higher_approver(
    payload: UserCreate, db: Session = Depends(get_db)
) -> UserResponse:
    has_users = db.query(User.id).first()
    if has_users:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Bootstrap is available only before the first user is created.",
        )
    if payload.role != UserRole.HIGHER:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="The first account must be a HIGHER approver.",
        )

    user = User(
        user_id=payload.user_id,
        password=hash_password(payload.password),
        full_name=payload.full_name,
        role=payload.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)


@router.post("", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def create_user(
    payload: UserCreate,
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HIGHER)),
) -> UserResponse:
    existing = db.query(User).filter(User.user_id == payload.user_id).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="A user with this user ID already exists.",
        )

    user = User(
        user_id=payload.user_id,
        password=hash_password(payload.password),
        full_name=payload.full_name,
        role=payload.role,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return UserResponse.model_validate(user)


@router.get("/me", response_model=UserResponse)
def read_current_user(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse.model_validate(current_user)


@router.get("", response_model=list[UserResponse])
def list_users(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HIGHER)),
) -> list[UserResponse]:
    users = db.query(User).order_by(User.created_at.desc()).all()
    return [UserResponse.model_validate(user) for user in users]


def ensure_not_last_higher(db: Session, user: User) -> None:
    if user.role != UserRole.HIGHER:
        return

    higher_count = db.query(User).filter(User.role == UserRole.HIGHER).count()
    if higher_count <= 1:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="At least one higher approver account must remain.",
        )


@router.patch("/{user_pk}", response_model=UserResponse)
def update_user(
    user_pk: int,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.HIGHER)),
) -> UserResponse:
    user = db.query(User).filter(User.id == user_pk).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User was not found.",
        )

    changes = payload.model_dump(exclude_unset=True)
    if user.id == current_user.id and (
        ("user_id" in changes and changes["user_id"] != user.user_id)
        or ("role" in changes and changes["role"] != user.role)
    ):
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You cannot change your own user ID or role while signed in.",
        )

    next_role = changes.get("role")
    if next_role and next_role != user.role:
        ensure_not_last_higher(db, user)

    next_user_id = changes.get("user_id")
    if next_user_id and next_user_id != user.user_id:
        existing = db.query(User).filter(User.user_id == next_user_id).first()
        if existing:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="A user with this user ID already exists.",
            )
        user.user_id = next_user_id

    if "password" in changes and changes["password"]:
        user.password = hash_password(changes["password"])
    if "full_name" in changes and changes["full_name"]:
        user.full_name = changes["full_name"]
    if next_role:
        user.role = next_role

    db.commit()
    db.refresh(user)

    return UserResponse.model_validate(user)


@router.delete("/{user_pk}", status_code=status.HTTP_204_NO_CONTENT)
def delete_user(
    user_pk: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.HIGHER)),
) -> None:
    user = db.query(User).filter(User.id == user_pk).first()
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User was not found.",
        )
    if user.id == current_user.id:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You cannot delete your own signed-in account.",
        )

    ensure_not_last_higher(db, user)

    if user.requests or user.approval_logs:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Users with submitted requests or approval history cannot be deleted.",
        )

    db.delete(user)
    db.commit()
