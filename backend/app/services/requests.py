from datetime import datetime

from fastapi import HTTPException, status
from sqlalchemy.orm import Session, joinedload

from app.models.approval_log import ApprovalLog
from app.models.enums import ApprovalAction, RequestStatus, UserRole
from app.models.request import Request
from app.models.user import User


ROLE_PENDING_STATUS = {
    UserRole.LOWER: RequestStatus.PENDING_LOWER,
    UserRole.MIDDLE: RequestStatus.PENDING_MIDDLE,
    UserRole.HIGHER: RequestStatus.PENDING_HIGHER,
}


def generate_request_id(db: Session) -> str:
    today = datetime.now().strftime("%Y%m%d")
    prefix = f"REQ-{today}-"
    count = db.query(Request).filter(Request.request_id.like(f"{prefix}%")).count()
    return f"{prefix}{count + 1:04d}"


def get_request_or_404(db: Session, request_id: str) -> Request:
    request = (
        db.query(Request)
        .options(
            joinedload(Request.submitter),
            joinedload(Request.logs).joinedload(ApprovalLog.approver),
        )
        .filter(Request.request_id == request_id)
        .first()
    )
    if not request:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Approval request was not found.",
        )
    return request


def ensure_can_act(user: User, request: Request) -> None:
    expected_status = ROLE_PENDING_STATUS.get(user.role)
    if request.status in {RequestStatus.APPROVED, RequestStatus.REJECTED}:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="This workflow has already been completed.",
        )
    if request.status != expected_status:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This request is not pending at your approval level.",
        )


def approve_request(
    db: Session, request: Request, approver: User, comments: str | None = None
) -> Request:
    ensure_can_act(approver, request)

    if approver.role == UserRole.LOWER:
        request.lower_approved = True
        request.status = RequestStatus.PENDING_MIDDLE
        action = ApprovalAction.FORWARDED
    elif approver.role == UserRole.MIDDLE:
        request.middle_approved = True
        request.status = RequestStatus.PENDING_HIGHER
        action = ApprovalAction.FORWARDED
    elif approver.role == UserRole.HIGHER:
        request.higher_approved = True
        request.status = RequestStatus.APPROVED
        action = ApprovalAction.APPROVED
    else:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Users cannot approve workflow requests.",
        )

    db.add(
        ApprovalLog(
            request=request,
            approver=approver,
            action=action,
            comments=comments,
        )
    )
    db.commit()
    db.refresh(request)
    return request


def reject_request(
    db: Session,
    request: Request,
    approver: User,
    reason: str,
    comments: str | None = None,
) -> Request:
    ensure_can_act(approver, request)
    request.status = RequestStatus.REJECTED
    request.rejection_reason = reason

    db.add(
        ApprovalLog(
            request=request,
            approver=approver,
            action=ApprovalAction.REJECTED,
            comments=comments or reason,
        )
    )
    db.commit()
    db.refresh(request)
    return request
