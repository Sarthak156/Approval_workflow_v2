from fastapi import APIRouter, Depends, File, Form, UploadFile, status
from sqlalchemy.orm import Session, joinedload

from app.api.dependencies import get_current_user, require_roles
from app.db.session import get_db
from app.models.approval_log import ApprovalLog
from app.models.enums import RequestStatus, UserRole
from app.models.request import Request
from app.models.user import User
from app.schemas.request import ApprovalDecision, RejectionDecision, RequestResponse
from app.services.files import save_upload
from app.services.requests import (
    ROLE_PENDING_STATUS,
    approve_request,
    generate_request_id,
    get_request_or_404,
    reject_request,
)

router = APIRouter()


def request_query(db: Session):
    return db.query(Request).options(
        joinedload(Request.submitter),
        joinedload(Request.logs).joinedload(ApprovalLog.approver),
    )


@router.post("", response_model=RequestResponse, status_code=status.HTTP_201_CREATED)
def create_request(
    document_name: str = Form(...),
    document_description: str | None = Form(None),
    request_message: str | None = Form(None),
    document: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.USER)),
) -> RequestResponse:
    request_id = generate_request_id(db)
    document_path = save_upload(document, request_id)

    request = Request(
        request_id=request_id,
        document_name=document_name,
        document_description=document_description,
        request_message=request_message,
        document_path=document_path,
        submitted_by=current_user.id,
        status=RequestStatus.PENDING_LOWER,
    )
    db.add(request)
    db.commit()

    created = get_request_or_404(db, request_id)
    return RequestResponse.model_validate(created)


@router.get("/my", response_model=list[RequestResponse])
def list_my_requests(
    db: Session = Depends(get_db), current_user: User = Depends(get_current_user)
) -> list[RequestResponse]:
    requests = (
        request_query(db)
        .filter(Request.submitted_by == current_user.id)
        .order_by(Request.created_at.desc())
        .all()
    )
    return [RequestResponse.model_validate(item) for item in requests]


@router.get("/pending", response_model=list[RequestResponse])
def list_pending_requests(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.LOWER, UserRole.MIDDLE, UserRole.HIGHER)),
) -> list[RequestResponse]:
    pending_status = ROLE_PENDING_STATUS[current_user.role]
    requests = (
        request_query(db)
        .filter(Request.status == pending_status)
        .order_by(Request.created_at.asc())
        .all()
    )
    return [RequestResponse.model_validate(item) for item in requests]


@router.get("", response_model=list[RequestResponse])
def list_all_requests(
    db: Session = Depends(get_db),
    _: User = Depends(require_roles(UserRole.HIGHER)),
) -> list[RequestResponse]:
    requests = request_query(db).order_by(Request.created_at.desc()).all()
    return [RequestResponse.model_validate(item) for item in requests]


@router.get("/{request_id}", response_model=RequestResponse)
def get_request(
    request_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
) -> RequestResponse:
    request = get_request_or_404(db, request_id)
    is_submitter = request.submitted_by == current_user.id
    is_approver = current_user.role in {UserRole.LOWER, UserRole.MIDDLE, UserRole.HIGHER}
    if not is_submitter and not is_approver:
        from fastapi import HTTPException

        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Access denied.")
    return RequestResponse.model_validate(request)


@router.post("/{request_id}/approve", response_model=RequestResponse)
def approve(
    request_id: str,
    payload: ApprovalDecision,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.LOWER, UserRole.MIDDLE, UserRole.HIGHER)),
) -> RequestResponse:
    request = get_request_or_404(db, request_id)
    updated = approve_request(db, request, current_user, payload.comments)
    return RequestResponse.model_validate(get_request_or_404(db, updated.request_id))


@router.post("/{request_id}/forward", response_model=RequestResponse)
def forward(
    request_id: str,
    payload: ApprovalDecision,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.LOWER, UserRole.MIDDLE)),
) -> RequestResponse:
    request = get_request_or_404(db, request_id)
    updated = approve_request(db, request, current_user, payload.comments)
    return RequestResponse.model_validate(get_request_or_404(db, updated.request_id))


@router.post("/{request_id}/reject", response_model=RequestResponse)
def reject(
    request_id: str,
    payload: RejectionDecision,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(UserRole.LOWER, UserRole.MIDDLE, UserRole.HIGHER)),
) -> RequestResponse:
    request = get_request_or_404(db, request_id)
    updated = reject_request(
        db,
        request,
        current_user,
        reason=payload.reason,
        comments=payload.comments,
    )
    return RequestResponse.model_validate(get_request_or_404(db, updated.request_id))
