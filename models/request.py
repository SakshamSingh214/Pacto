
from datetime import datetime, timezone
from pydantic import BaseModel, ConfigDict, model_validator
class MetadataModel(BaseModel):
    title: str
    description: str
    timestamp: str


class FieldModel(BaseModel):
    respondent_id: int
    personal_info: dict
    file_formats: dict


class ValidationModel(BaseModel):
    validation_rules: dict


class OrganizationModel(BaseModel):
    metadata: MetadataModel
    fields: FieldModel
    validation: ValidationModel
    deadline: datetime | None = None

    @model_validator(mode="after")
    def validate_deadline(self):
        if self.deadline is not None:
            if self.deadline.tzinfo is None:
                raise ValueError(
                    "Deadline must include a timezone"
                )

            if self.deadline <= datetime.now(timezone.utc):
                raise ValueError(
                    "Deadline must be in the future"
                )

        return self


class ContractAmendmentModel(BaseModel):
    model_config = ConfigDict(extra="forbid")

    fields: dict | None = None
    validation_rules: dict | None = None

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

class RequestDeadlineUpdateModel(BaseModel):
    deadline: datetime | None

    @model_validator(mode="after")
    def validate_deadline(self):
        if self.deadline is not None:
            if self.deadline.tzinfo is None:
                raise ValueError(
                    "Deadline must include a timezone"
                )

            if self.deadline <= datetime.now(timezone.utc):
                raise ValueError(
                    "Deadline must be in the future"
                )

        return self

