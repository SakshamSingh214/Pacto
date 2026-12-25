from sqlalchemy import (
    ForeignKey,
    String,
    DateTime,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from database.base import Base


class Notification(Base):
    __tablename__ = "notifications"

    id: Mapped[int] = mapped_column(primary_key=True)

    # Keep notification history even if the request is deleted.
    request_id: Mapped[int | None] = mapped_column(
        ForeignKey("requests.id", ondelete="SET NULL"),
        nullable=True,
    )

    # Organization recipient
    organization_id: Mapped[int | None] = mapped_column(
    ForeignKey("organizations.id", ondelete="SET NULL"),
    nullable=True,
    )

    # Respondent recipient
    respondent_id: Mapped[int | None] = mapped_column(
        ForeignKey("respondents.id", ondelete="SET NULL"),
        nullable=True,
    )

    recipient_type: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
    )

    notification_type: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    channel: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="IN_APP",
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="PENDING",
    )

    payload: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict,
    )

    scheduled_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    sent_at: Mapped[DateTime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    error: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    dedupe_key: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        unique=True,
    )
    
    is_read: Mapped[bool] = mapped_column(
    default=False,
    nullable=False,
    server_default="false",
    )

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )