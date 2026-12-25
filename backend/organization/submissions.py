from sqlalchemy import select
from database.connection import SessionLocal
from database.orm import Audit, Submission,Request,Respondent,RequestRespondent
from models.submission import BusinessDataModel, AuditableDataModel
from backend.respondent.submission import validate_submission
from sqlalchemy.dialects.postgresql import insert as pg_insert
from database.orm.notification import Notification
from sqlalchemy import func
def get_organization_submissions(
    organization_id: int,
    current_user_id: int,
    role: str,
):
    with SessionLocal() as session:
        stmt = (
            select(Submission)
            .join(Request, Request.id == Submission.request_id)
            .where(Request.organization_id == organization_id)
        )

        if role == "MEMBER":
            respondent_id = session.scalar(
                select(Respondent.id).where(
                    Respondent.user_id == current_user_id
                )
            )
            if respondent_id is None:
                return []

            stmt = stmt.where(Submission.respondent_id == respondent_id)

        elif role not in {"OWNER", "ADMIN"}:
            return []

        submissions = session.scalars(
            stmt.order_by(Submission.id)
        ).all()

        return [
            BusinessDataModel(
                respondent_id=submission.respondent_id,
                data=submission.submission_details,
            )
            for submission in submissions
        ]
def get_particular_submission(
    respondent_id: int,
    submission_id: int,
):
    with SessionLocal() as session:
        submission = session.scalar(
            select(Submission).where(
                Submission.id == submission_id,
                Submission.respondent_id == respondent_id,
            )
        )

        if submission is None:
            return None

        return BusinessDataModel(
            respondent_id=submission.respondent_id,
            data=submission.submission_details,
        )


def get_submission_status(
    respondent_id: int,
    submission_id: int,
):
    with SessionLocal() as session:
        audit = session.scalar(
            select(Audit)
            .where(
                Audit.respondent_id == respondent_id,
                Audit.submission_id == submission_id,
            )
            .order_by(Audit.created_at.desc(), Audit.id.desc())
            .limit(1)
        )

        if audit is None:
            return None

        return AuditableDataModel(
            respondent_id=respondent_id,
            submission_id=submission_id,
            timestamp=audit.created_at.isoformat(),
            status=audit.action,
            outcome=audit.reason or "Audit event recorded",
        )


def modify_submission(
    respondent_id: int,
    submission_id: int,
    updated_data: BusinessDataModel,
):
    if updated_data.respondent_id != respondent_id:
        return None

    with SessionLocal.begin() as session:
        submission = session.scalar(
            select(Submission).where(
                Submission.id == submission_id,
                Submission.respondent_id == respondent_id,
            )
        )
        if submission is None:
            return None
        request = session.get(Request, submission.request_id)
        if request is None:
            return None
        valid, outcome = validate_submission(
            updated_data.data,
            request.validation_rules or {},
        )
        if not valid:
            return {
                "status": "failed",
                "outcome": outcome,
            }
        submission.submission_details = updated_data.data
        session.add(
            Audit(
                respondent_id=respondent_id,
                submission_id=submission_id,
                action="SUBMISSION_UPDATED",
                reason="Submission data updated",
                details={
                    "updated_fields": list(updated_data.data.keys()),
                },
            )
        )

        session.flush()

        result = {
            "status": "updated",
            "respondent_id": respondent_id,
            "submission_id": submission_id,
            "data": submission.submission_details,
        }

    return result
def create_notification(
    session,
    *,
    request_id: int,
    organization_id: int,
    notification_type: str,
    dedupe_key: str,
    payload: dict,
):
    statement = (
        pg_insert(Notification)
        .values(
            request_id=request_id,
            organization_id=organization_id,
            recipient_type="ORGANIZATION",
            notification_type=notification_type,
            channel="IN_APP",
            status="SENT",
            sent_at=func.now(),
            payload=payload,
            dedupe_key=dedupe_key,
        )
        .on_conflict_do_nothing(
            index_elements=[Notification.dedupe_key]
        )
    )

    session.execute(statement)
def create_submission(
    request_id: int,
    submission_data: BusinessDataModel,
    current_user_id:int
):
    with SessionLocal.begin() as session:
        request = session.get(Request, request_id)
        if request is None or request.status != "OPEN":
            return None
        respondent = session.scalar(
            select(Respondent).where(
                Respondent.id == submission_data.respondent_id,
                Respondent.user_id == current_user_id,
            )
        )
        if respondent is None:
            return {"status": "forbidden"}
        assignment_exists = session.scalar(
            select(RequestRespondent.id).where(
                RequestRespondent.request_id == request_id,
                RequestRespondent.respondent_id == respondent.id,
            )
        )
        if assignment_exists is None:
            return {"status": "forbidden"}
        valid, outcome = validate_submission(
            submission_data.data,
            request.validation_rules or {},
        )

        if not valid:
            return {
                "status": "failed",
                "outcome": outcome,
            }

        # Check whether the respondent was already complete.
        previous_submission = session.scalar(
            select(Submission)
            .where(
                Submission.request_id == request_id,
                Submission.respondent_id == respondent.id,
            )
            .order_by(
                Submission.updated_at.desc(),
                Submission.id.desc(),
            )
            .limit(1)
        )

        was_complete = False

        if previous_submission is not None:
            was_complete, _ = validate_submission(
                previous_submission.submission_details,
                request.validation_rules or {},
            )

        submission = Submission(
            respondent_id=respondent.id,
            request_id=request_id,
            submission_details=submission_data.data,
        )

        session.add(submission)
        session.flush()

        submission_id = submission.id

        session.add(
            Audit(
                respondent_id=respondent.id,
                submission_id=submission_id,
                action="SUBMISSION_CREATED",
                reason="Submission created",
                details={"request_id": request_id},
            )
        )

        # Notify the organization only on first completion.
        if not was_complete and request.organization_id is not None:
            create_notification(
                session,
                request_id=request_id,
                organization_id=request.organization_id,
                notification_type="RESPONDENT_COMPLETED",
                dedupe_key=(
                    f"respondent_completed:{request_id}:{respondent.id}"
                ),
                payload={
                    "request_title": request.request_title,
                    "respondent_id": respondent.id,
                    "submission_id": submission_id,
                    "message": (
                        f"Respondent {respondent.id} completed "
                        f"'{request.request_title}'."
                    ),
                },
            )

        result = {
            "status": "created",
            "submission_id": submission_id,
            "respondent_id": respondent.id,
            "request_id": request_id,
            "data": submission_data.data,
        }

    return result

def get_respondent_completion(
    request_id: int,
    respondent_id: int,
):
    with SessionLocal() as session:
        request = session.get(Request, request_id)
        if request is None:
            return None

        respondent = session.get(Respondent, respondent_id)
        if respondent is None:
            return None

        submission = session.scalar(
            select(Submission)
            .where(
                Submission.request_id == request_id,
                Submission.respondent_id == respondent_id,
            )
            .order_by(
                Submission.updated_at.desc(),
                Submission.id.desc(),
            )
            .limit(1)
        )

        if submission is None:
            return {
                "request_id": request_id,
                "respondent_id": respondent_id,
                "submission_id": None,
                "status": "NOT_SUBMITTED",
                "issues": [],
            }

        valid, outcome = validate_submission(
            submission.submission_details,
            request.validation_rules or {},
        )

        return {
            "request_id": request_id,
            "respondent_id": respondent_id,
            "submission_id": submission.id,
            "status": "COMPLETE" if valid else "INCOMPLETE",
            "issues": [] if valid else [outcome],
        }

def get_request_progress(request_id: int):
    with SessionLocal() as session:
        request = session.get(Request, request_id)

        if request is None:
            return None

        respondents = session.scalars(
            select(Respondent).order_by(Respondent.id)
        ).all()

        submissions = session.scalars(
            select(Submission)
            .where(Submission.request_id == request_id)
            .order_by(
                Submission.updated_at.desc(),
                Submission.id.desc(),
            )
        ).all()

        # Keep only the latest submission for each respondent.
        latest_submissions = {}

        for submission in submissions:
            if submission.respondent_id not in latest_submissions:
                latest_submissions[submission.respondent_id] = submission

        completed = 0
        incomplete = 0
        not_submitted = 0

        for respondent in respondents:
            submission = latest_submissions.get(respondent.id)

            if submission is None:
                not_submitted += 1
                continue

            valid, _ = validate_submission(
                submission.submission_details,
                request.validation_rules or {},
            )

            if valid:
                completed += 1
            else:
                incomplete += 1

        total_respondents = len(respondents)

        completion_percentage = (
            round((completed / total_respondents) * 100, 2)
            if total_respondents > 0
            else 0.0
        )

        return {
            "request_id": request_id,
            "total_respondents": total_respondents,
            "completed": completed,
            "incomplete": incomplete,
            "not_submitted": not_submitted,
            "completion_percentage": completion_percentage,
        }
