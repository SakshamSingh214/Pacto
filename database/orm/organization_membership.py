from datetime import datetime

from sqlalchemy import (
    String, DateTime, ForeignKey,
    UniqueConstraint, CheckConstraint, Index,func,text,Boolean
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database.base import Base


class OrganizationMembership(Base):
    __tablename__ = "organization_memberships"

    __table_args__ = (
        UniqueConstraint(
            "user_id",
            "organization_id",
            name="uq_user_organization_membership"
        ),
        CheckConstraint(
            "role IN ('OWNER', 'ADMIN', 'MEMBER')",
            name="ck_organization_membership_role"
        ),
        Index(
            "uq_organization_single_owner",
            "organization_id",
            unique=True,
            postgresql_where=text("role = 'OWNER'"),
        )
    )

    id: Mapped[int] = mapped_column(primary_key=True)

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    organization_id: Mapped[int] = mapped_column(
        ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False,
        index=True
    )

    role: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="MEMBER",
        server_default="MEMBER"
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
        )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now()
    )

    user: Mapped["User"] = relationship(
        back_populates="organization_memberships"
    )

    organization: Mapped["Organization"] = relationship(
        back_populates="memberships"
    )