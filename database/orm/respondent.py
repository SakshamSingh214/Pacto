from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.base import Base
# from database.orm.submission import Submission
# from database.orm.audit import Audit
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