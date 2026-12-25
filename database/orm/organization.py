from datetime import datetime

from sqlalchemy import String, DateTime, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


class Organization(Base):
    __tablename__ = "organizations"

    id: Mapped[int] = mapped_column(primary_key=True)

    name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
        unique=True,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    requests: Mapped[list["Request"]] = relationship(
        back_populates="organization"
    )
    memberships: Mapped[list["OrganizationMembership"]] = relationship(
    back_populates="organization",
    cascade="all, delete-orphan",
    passive_deletes=True
)