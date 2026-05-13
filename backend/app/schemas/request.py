from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.models.enums import ApprovalAction, RequestStatus


class ApprovalDecision(BaseModel):
    comments: str | None = None


class RejectionDecision(BaseModel):
    reason: str
    comments: str | None = None


class SubmitterSummary(BaseModel):
    user_id: str
    full_name: str

    model_config = ConfigDict(from_attributes=True)


class ApprovalLogResponse(BaseModel):
    id: int
    action: ApprovalAction
    comments: str | None
    created_at: datetime
    approver: SubmitterSummary

    model_config = ConfigDict(from_attributes=True)


class RequestResponse(BaseModel):
    id: int
    request_id: str
    document_name: str
    document_description: str | None
    request_message: str | None
    document_path: str | None
    status: RequestStatus
    lower_approved: bool
    middle_approved: bool
    higher_approved: bool
    rejection_reason: str | None
    created_at: datetime
    submitter: SubmitterSummary
    logs: list[ApprovalLogResponse] = []

    model_config = ConfigDict(from_attributes=True)
