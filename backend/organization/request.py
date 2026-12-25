from models.request import OrganizationModel,RequestDeadlineUpdateModel
from datetime import datetime, timezone
from sqlalchemy import select
from models.request import OrganizationModel, ContractAmendmentModel
from database.connection import SessionLocal
from database.orm import Audit,Request
from backend.respondent.submission import validate_contract
from backend.organization.submissions import get_request_progress
def create_request(request: OrganizationModel,organization_id:int):
    contract_valid, outcome = validate_contract(
        request.validation.validation_rules
    )

    if not contract_valid:
        raise ValueError(outcome)

    with SessionLocal.begin() as session:
        db_request = Request(
            organization_id=organization_id,
            request_title=request.metadata.title,
            request_description=request.metadata.description,
            status="OPEN",
            fields={
                "personal_info": request.fields.personal_info,
                "file_formats": request.fields.file_formats,
            },
            validation_rules=request.validation.validation_rules,
            deadline=request.deadline,
        )

        session.add(db_request)
        session.flush()

        request_id = db_request.id

        session.add(
            Audit(
                action="REQUEST_CREATED",
                reason="Request created",
                details={
                    "request_id": request_id,
                    "organization_id": organization_id,
                    "initial_status": db_request.status,
                    "deadline": (
                        db_request.deadline.isoformat()
                        if db_request.deadline else None
                    ),
                },
            )
        )

    return {
        "status": "created",
        "request_id": request_id,
    }
def update_request_status(request_id: int, new_status: str):
    if new_status not in ["OPEN", "CLOSED"]:
        return {
            "request_id": request_id,
            "status": "failed",
            "outcome": "Invalid request status",
        }

    with SessionLocal.begin() as session:
        db_request = session.get(Request, request_id)

        if db_request is None:
            return {
                "request_id": request_id,
                "status": "failed",
                "outcome": "Request not found",
            }
        previous_status = db_request.status
        if previous_status == new_status:
            return {
                "request_id": request_id,
                "status": new_status,
                "outcome": "No status change",
            }
        db_request.status = new_status
        session.add(
                    Audit(
                        action="REQUEST_STATUS_CHANGED",
                        reason="Request status changed",
                        details={
                            "request_id": request_id,
                            "previous_status": previous_status,
                            "new_status": new_status,
                        },
                    )
                )
        session.flush()

    return {
        "request_id": request_id,
        "status": new_status,
    }

def get_request_audit_history(request_id: int):
    with SessionLocal() as session:
        # Verify that the request exists.
        db_request = session.get(Request, request_id)

        if db_request is None:
            return None

        audits = session.scalars(
            select(Audit)
            .where(
                Audit.details["request_id"].astext == str(request_id)
            )
            .order_by(Audit.created_at, Audit.id)
        ).all()

        return [
            {
                "audit_id": audit.id,
                "timestamp": audit.created_at,
                "action": audit.action,
                "reason": audit.reason,
                "details": audit.details,
            }
            for audit in audits
        ]

def amend_request_contract(
    request_id: int,
    amendment: ContractAmendmentModel,
):
    with SessionLocal.begin() as session:
        db_request = session.get(Request, request_id)

        if db_request is None:
            return None

        previous_fields = db_request.fields
        previous_rules = db_request.validation_rules

        new_fields = (
            amendment.fields
            if amendment.fields is not None
            else previous_fields
        )
        new_rules = (
            amendment.validation_rules
            if amendment.validation_rules is not None
            else previous_rules
        )

        # Validate the complete resulting contract before changing anything.
        contract_valid, outcome = validate_contract(new_rules)

        if not contract_valid:
            return {
                "status": "failed",
                "outcome": outcome,
            }

        changed_sections = {}

        if new_fields != previous_fields:
            changed_sections["fields"] = {
                "previous": previous_fields,
                "new": new_fields,
            }

        if new_rules != previous_rules:
            changed_sections["validation_rules"] = {
                "previous": previous_rules,
                "new": new_rules,
            }

        if not changed_sections:
            return {
                "status": "unchanged",
                "request_id": request_id,
                "message": "Contract already has these values",
            }

        db_request.fields = new_fields
        db_request.validation_rules = new_rules

        session.add(
            Audit(
                action="REQUEST_CONTRACT_AMENDED",
                reason="Request contract amended",
                details={
                    "request_id": request_id,
                    "changed_sections": changed_sections,
                },
            )
        )

        session.flush()

    return {
        "status": "updated",
        "request_id": request_id,
        "changed_sections": list(changed_sections.keys()),
    }
def update_request_deadline(
    request_id: int,
    deadline_update: RequestDeadlineUpdateModel,
):
    new_deadline = deadline_update.deadline

    if new_deadline is not None:
        if new_deadline.tzinfo is None:
            return {
                "status": "failed",
                "outcome": "Deadline must include a timezone",
            }

        if new_deadline <= datetime.now(timezone.utc):
            return {
                "status": "failed",
                "outcome": "Deadline must be in the future",
            }

    with SessionLocal.begin() as session:
        db_request = session.get(Request, request_id)

        if db_request is None:
            return None

        previous_deadline = db_request.deadline

        if previous_deadline == new_deadline:
            return {
                "status": "unchanged",
                "request_id": request_id,
                "deadline": (
                    new_deadline.isoformat()
                    if new_deadline
                    else None
                ),
            }

        db_request.deadline = new_deadline

        session.add(
            Audit(
                action="REQUEST_DEADLINE_CHANGED",
                reason="Request deadline changed",
                details={
                    "request_id": request_id,
                    "previous_deadline": (
                        previous_deadline.isoformat()
                        if previous_deadline
                        else None
                    ),
                    "new_deadline": (
                        new_deadline.isoformat()
                        if new_deadline
                        else None
                    ),
                },
            )
        )

        session.flush()

    return {
        "status": "updated",
        "request_id": request_id,
        "deadline": (
            new_deadline.isoformat()
            if new_deadline
            else None
        ),
    }

def get_request_deadline_status(request_id: int):
    with SessionLocal() as session:
        db_request = session.get(Request, request_id)

        if db_request is None:
            return None

        deadline = db_request.deadline
        request_status = db_request.status

    if deadline is None:
        return {
            "request_id": request_id,
            "request_status": request_status,
            "deadline": None,
            "deadline_status": "NO_DEADLINE",
            "remaining_seconds": None,
        }

    progress = get_request_progress(request_id)

    if progress is None:
        return None

    now = datetime.now(timezone.utc)
    remaining = (deadline - now).total_seconds()

    total = progress["total_respondents"]
    completed = progress["completed"]

    all_completed = total > 0 and completed == total

    if all_completed:
        deadline_status = "COMPLETED"
    elif remaining <= 0:
        deadline_status = "OVERDUE"
    elif remaining <= 24 * 60 * 60:
        deadline_status = "DUE_SOON"
    else:
        deadline_status = "UPCOMING"

    return {
        "request_id": request_id,
        "request_status": request_status,
        "deadline": deadline.isoformat(),
        "deadline_status": deadline_status,
        "remaining_seconds": max(0, int(remaining)),
        "completed": completed,
        "incomplete": progress["incomplete"],
        "not_submitted": progress["not_submitted"],
        "total_respondents": total,
    }
