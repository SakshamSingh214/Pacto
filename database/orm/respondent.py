from sqlalchemy import String,ForeignKey
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.base import Base
class Respondent(Base):
    __tablename__="respondents"
    id: Mapped[int] = mapped_column(primary_key=True)
    respondent_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False
    )
    submissions: Mapped[list["Submission"]] = relationship(
        back_populates="respondent",
        cascade="all, delete-orphan",
        passive_deletes=True
    )
    audits: Mapped[list["Audit"]] = relationship(
        back_populates="respondent",
        passive_deletes=True
    )
    user_id: Mapped[int | None] = mapped_column(
    ForeignKey("users.id", ondelete="SET NULL"),
    nullable=True,
    unique=True,
    index=True
    )
    user: Mapped["User | None"] = relationship(
    back_populates="respondent"
    )
    request_assignments: Mapped[list["RequestRespondent"]] = relationship(
    back_populates="respondent",
    cascade="all, delete-orphan",
    passive_deletes=True,
    )