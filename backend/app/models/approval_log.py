from sqlalchemy import DateTime, Enum, ForeignKey, Integer, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.session import Base
from app.models.enums import ApprovalAction


class ApprovalLog(Base):
    __tablename__ = "approval_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, index=True)
    request_id: Mapped[int] = mapped_column(ForeignKey("requests.id"))
    approved_by: Mapped[int] = mapped_column(ForeignKey("users.id"))
    action: Mapped[ApprovalAction] = mapped_column(
        Enum(ApprovalAction, values_callable=lambda enum: [item.value for item in enum])
    )
    comments: Mapped[str | None] = mapped_column(Text)
    created_at = mapped_column(DateTime(timezone=True), server_default=func.now())

    organization_id: Mapped[int | None] = mapped_column(ForeignKey("organizations.id"), nullable=True)
    organization = relationship("Organization", back_populates="approval_logs")

    request = relationship("Request", back_populates="logs")
    approver = relationship("User", back_populates="approval_logs")
