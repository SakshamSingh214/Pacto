
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


class RequestRespondent(Base):
    __tablename__ = "request_respondents"

    __table_args__ = (
        UniqueConstraint(
            "request_id",
            "respondent_id",
            name="uq_request_respondent",
        ),
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    request_id: Mapped[int] = mapped_column(
        ForeignKey("requests.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    respondent_id: Mapped[int] = mapped_column(
        ForeignKey("respondents.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    request: Mapped["Request"] = relationship(
        back_populates="respondent_assignments"
    )

    respondent: Mapped["Respondent"] = relationship(
        back_populates="request_assignments"
    )
