from sqlalchemy import ForeignKey, DateTime, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.base import Base
# from database.orm.request import Request
# from database.orm.respondent import Respondent
# from database.orm.audit import Audit
class Submission(Base):
    __tablename__ = "submissions"

    id: Mapped[int] = mapped_column(primary_key=True)

    respondent_id: Mapped[int] = mapped_column(
        ForeignKey("respondents.id", ondelete="CASCADE"),
        nullable=False
    )

    request_id: Mapped[int] = mapped_column(
        ForeignKey("requests.id", ondelete="RESTRICT"),
        nullable=False
    )

    submission_details: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False
    )

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    updated_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False
    )

    respondent: Mapped["Respondent"] = relationship(
        back_populates="submissions"
    )

    request: Mapped["Request"] = relationship(
        back_populates="submissions"
    )

    audits: Mapped[list["Audit"]] = relationship(
        back_populates="submission",
        passive_deletes=True
    )