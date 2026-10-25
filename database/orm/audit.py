from sqlalchemy import ForeignKey, String, DateTime, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.base import Base
# from database.orm.request import Request
# from database.orm.respondent import Respondent
# from database.orm.submission import Submission
class Audit(Base):
    __tablename__ = "audits"

    id: Mapped[int] = mapped_column(primary_key=True)

    respondent_id: Mapped[int | None] = mapped_column(
        ForeignKey("respondents.id", ondelete="SET NULL"),
        nullable=True
    )

    submission_id: Mapped[int | None] = mapped_column(
        ForeignKey("submissions.id", ondelete="SET NULL"),
        nullable=True
    )

    action: Mapped[str] = mapped_column(String(50), nullable=False)

    created_at: Mapped[DateTime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False
    )

    reason: Mapped[str | None] = mapped_column(Text, nullable=True)

    details: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
        default=dict
    )

    respondent: Mapped["Respondent | None"] = relationship(
        back_populates="audits"
    )

    submission: Mapped["Submission | None"] = relationship(
        back_populates="audits"
    )