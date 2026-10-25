from sqlalchemy import String, Text
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.base import Base
# from database.orm.submission import Submission
class Request(Base):
    __tablename__ = "requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    request_title: Mapped[str] = mapped_column(String(200), nullable=False)
    request_description: Mapped[str | None] = mapped_column(Text, nullable=True)
    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="OPEN"
    )
    fields: Mapped[dict] = mapped_column(JSONB, nullable=False)
    validation_rules: Mapped[dict] = mapped_column(JSONB, nullable=False)
    submissions: Mapped[list["Submission"]] = relationship(
        back_populates="request"
    )