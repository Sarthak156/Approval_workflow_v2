from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.enums import RequestStatus


class Request(Base):
    __tablename__ = "requests"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    request_id: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    document_name: Mapped[str] = mapped_column(String(255))
    document_description: Mapped[str | None] = mapped_column(Text)
    request_message: Mapped[str | None] = mapped_column(Text)
    document_path: Mapped[str | None] = mapped_column(String(255))
    submitted_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    status: Mapped[RequestStatus] = mapped_column(
        Enum(RequestStatus, values_callable=lambda enum: [item.value for item in enum])
    )
    lower_approved: Mapped[bool] = mapped_column(Boolean, default=False)
    middle_approved: Mapped[bool] = mapped_column(Boolean, default=False)
    higher_approved: Mapped[bool] = mapped_column(Boolean, default=False)
    rejection_reason: Mapped[str | None] = mapped_column(Text)
    created_at = mapped_column(DateTime(timezone=True), server_default=func.now())

    organization_id: Mapped[int | None] = mapped_column(ForeignKey("organizations.id"), nullable=True)
    organization = relationship("Organization", back_populates="requests")

    submitter = relationship("User", back_populates="requests")
    logs = relationship("ApprovalLog", back_populates="request")
