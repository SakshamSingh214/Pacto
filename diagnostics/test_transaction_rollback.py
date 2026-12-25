
from sqlalchemy import event, func, select
from sqlalchemy.orm import Session

from database.connection import SessionLocal
from database.orm import Audit, Submission
from models.submission import BusinessDataModel
from backend.organization.submissions import create_submission


def fail_on_creation_audit(session, flush_context, instances):
    for obj in session.new:
        if isinstance(obj, Audit) and obj.action == "SUBMISSION_CREATED":
            raise RuntimeError("TEST: Forced audit insertion failure")


def submission_count():
    with SessionLocal() as session:
        return session.scalar(
            select(func.count())
            .select_from(Submission)
            .where(Submission.request_id == 7)
        )


def audit_count():
    with SessionLocal() as session:
        return session.scalar(
            select(func.count())
            .select_from(Audit)
            .where(
                Audit.action == "SUBMISSION_CREATED",
                Audit.details["request_id"].astext == "7",
            )
        )


before_submissions = submission_count()
before_audits = audit_count()

event.listen(Session, "before_flush", fail_on_creation_audit)

try:
    test_data = BusinessDataModel(
        respondent_id=7,
        data={
            "personal_info": {
                "name": "Rollback Test",
                "email": "rollback-test@example.com",
            }
        },
    )

    try:
        create_submission(7, test_data)
        print("FAIL: Expected the forced audit failure.")
    except RuntimeError as exc:
        if str(exc) != "TEST: Forced audit insertion failure":
            raise
        print("PASS: Audit insertion failure was triggered.")

finally:
    event.remove(Session, "before_flush", fail_on_creation_audit)

after_submissions = submission_count()
after_audits = audit_count()

print(f"Submissions: {before_submissions} -> {after_submissions}")
print(f"Creation audits: {before_audits} -> {after_audits}")

if (
    before_submissions == after_submissions
    and before_audits == after_audits
):
    print("PASS: Transaction rolled back both changes.")
else:
    print("FAIL: Database counts changed. Investigate before continuing.")
