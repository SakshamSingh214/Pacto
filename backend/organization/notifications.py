from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert

from database.connection import SessionLocal
from database.orm import Request, Respondent, Submission
from database.orm.notification import Notification
from backend.respondent.submission import validate_submission


def generate_deadline_notifications(now: datetime | None = None):
    now = now or datetime.now(timezone.utc)

    if now.tzinfo is None:
        raise ValueError("now must include a timezone")

    reminder_window = now + timedelta(hours=24)

    created = {
        "respondent_reminders": 0,
        "organization_overdue": 0,
    }

    with SessionLocal.begin() as session:
        requests = session.scalars(
            select(Request).where(
                Request.status == "OPEN",
                Request.deadline.is_not(None),
                Request.deadline <= reminder_window,
            )
        ).all()

        respondents = session.scalars(
            select(Respondent).order_by(Respondent.id)
        ).all()

        for request in requests:
            deadline = request.deadline
            deadline_key = deadline.isoformat()

            submissions = session.scalars(
                select(Submission)
                .where(Submission.request_id == request.id)
                .order_by(
                    Submission.updated_at.desc(),
                    Submission.id.desc(),
                )
            ).all()

            latest_submissions = {}

            for submission in submissions:
                if submission.respondent_id not in latest_submissions:
                    latest_submissions[submission.respondent_id] = submission

            incomplete_respondents = []

            for respondent in respondents:
                submission = latest_submissions.get(respondent.id)

                if submission is None:
                    incomplete_respondents.append(respondent)
                    continue

                valid, _ = validate_submission(
                    submission.submission_details,
                    request.validation_rules or {},
                )

                if not valid:
                    incomplete_respondents.append(respondent)

            # Everyone has completed, or there are no respondents.
            if not incomplete_respondents:
                continue

            remaining = (deadline - now).total_seconds()

            # Respondent reminders.
            for respondent in incomplete_respondents:
                reminder = None

                if 0 < remaining <= 24 * 60 * 60:
                    reminder = {
                        "type": "DEADLINE_REMINDER_24H",
                        "scheduled_at": deadline - timedelta(hours=24),
                    }

                elif remaining <= 0:
                    reminder = {
                        "type": "DEADLINE_REMINDER_AT_DEADLINE",
                        "scheduled_at": deadline,
                    }

                if reminder is None:
                    continue

                statement = (
                    pg_insert(Notification)
                    .values(
                        request_id=request.id,
                        respondent_id=respondent.id,
                        recipient_type="RESPONDENT",
                        notification_type=reminder["type"],
                        channel="IN_APP",
                        status="PENDING",
                        scheduled_at=reminder["scheduled_at"],
                        dedupe_key=(
                            f"{reminder['type']}:{request.id}:"
                            f"{respondent.id}:{deadline_key}"
                        ),
                        payload={
                            "request_title": request.request_title,
                            "deadline": deadline_key,
                            "message": (
                                f"'{request.request_title}' "
                                f"has a deadline of {deadline_key}."
                            ),
                        },
                    )
                    .on_conflict_do_nothing(
                        index_elements=[Notification.dedupe_key]
                    )
                )

                result = session.execute(statement)

                if result.rowcount:
                    created["respondent_reminders"] += 1

            # One overdue notification per organization/request/deadline.
            if (
                remaining <= 0
                and request.organization_id is not None
            ):
                statement = (
                    pg_insert(Notification)
                    .values(
                        request_id=request.id,
                        organization_id=request.organization_id,
                        recipient_type="ORGANIZATION",
                        notification_type="REQUEST_OVERDUE",
                        channel="IN_APP",
                        status="PENDING",
                        scheduled_at=deadline,
                        dedupe_key=(
                            f"request_overdue:{request.id}:{deadline_key}"
                        ),
                        payload={
                            "request_title": request.request_title,
                            "deadline": deadline_key,
                            "incomplete_respondents": [
                                respondent.id
                                for respondent in incomplete_respondents
                            ],
                            "message": (
                                f"'{request.request_title}' is overdue. "
                                f"{len(incomplete_respondents)} "
                                "respondent(s) have not completed it."
                            ),
                        },
                    )
                    .on_conflict_do_nothing(
                        index_elements=[Notification.dedupe_key]
                    )
                )

                result = session.execute(statement)

                if result.rowcount:
                    created["organization_overdue"] += 1

    return {
        "status": "processed",
        **created,
    }