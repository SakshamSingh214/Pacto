from sqlalchemy import String, Text, DateTime,Integer,ForeignKey
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship
from database.base import Base
from typing import Any
from pydantic import BaseModel, ConfigDict, model_validator
from datetime import datetime
class Request(Base):
    __tablename__ = "requests"

    id: Mapped[int] = mapped_column(primary_key=True)
    organization_id: Mapped[int | None] = mapped_column(
    ForeignKey("organizations.id", ondelete="RESTRICT"),
    nullable=True,
    index=True,
)
    request_title: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    request_description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    status: Mapped[str] = mapped_column(
        String(20),
        nullable=False,
        default="OPEN",
    )

    fields: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
    )

    validation_rules: Mapped[dict] = mapped_column(
        JSONB,
        nullable=False,
    )

    deadline: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    submissions: Mapped[list["Submission"]] = relationship(
        back_populates="request"
    )
    organization: Mapped["Organization | None"] = relationship(
    back_populates="requests"
)
    respondent_assignments: Mapped[list["RequestRespondent"]] = relationship(
    back_populates="request",
    cascade="all, delete-orphan",
    passive_deletes=True,
)
class ContractAmendmentModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    # Omitted sections remain unchanged.
    fields: dict[str, dict[str, Any]] | None = None
    validation_rules: dict[str, Any] | None = None

    @model_validator(mode="after")
    def validate_amendment(self):
        if self.fields is None and self.validation_rules is None:
            raise ValueError(
                "Provide fields, validation_rules, or both"
            )

        if self.fields is not None:
            expected_keys = {"personal_info", "file_formats"}

            if set(self.fields.keys()) != expected_keys:
                raise ValueError(
                    "fields must contain personal_info and file_formats"
                )

        return self
