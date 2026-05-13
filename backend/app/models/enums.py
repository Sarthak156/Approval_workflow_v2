from enum import StrEnum


class UserRole(StrEnum):
    ADMIN = "ADMIN"
    USER = "USER"
    LOWER = "LOWER"
    MIDDLE = "MIDDLE"
    HIGHER = "HIGHER"


class RequestStatus(StrEnum):
    PENDING_LOWER = "PENDING_LOWER"
    PENDING_MIDDLE = "PENDING_MIDDLE"
    PENDING_HIGHER = "PENDING_HIGHER"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"


class ApprovalAction(StrEnum):
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    FORWARDED = "FORWARDED"
