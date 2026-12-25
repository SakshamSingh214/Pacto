
from sqlalchemy import event, func, select
from sqlalchemy.orm import Session

from database.connection import SessionLocal
from database.orm import Audit, Submission
from models.submission import BusinessDataModel
from backend.organization.submissions import modify_submission


RESPONDENT_ID = 7
SUBMISSION_ID = 8


def fail_on_update_audit(session, flush_context, instances):
    for obj in session.new:
        if isinstance(obj, Audit) and obj.action == "SUBMISSION_UPDATED":
            raise RuntimeError("TEST: Forced update-audit failure")


def get_submission_data():
    with SessionLocal() as session:
        submission = session.get(Submission, SUBMISSION_ID)
        if submission is None:
            raise RuntimeError(f"Submission {SUBMISSION_ID} does not exist")
        if submission.respondent_id != RESPONDENT_ID:
            raise RuntimeError("Submission does not belong to respondent 7")
        return submission.submission_details


def get_update_audit_count():
    with SessionLocal() as session:
        return session.scalar(
            select(func.count())
            .select_from(Audit)
            .where(
                Audit.action == "SUBMISSION_UPDATED",
                Audit.submission_id == SUBMISSION_ID,
            )
        )


before_data = get_submission_data()
before_audits = get_update_audit_count()

event.listen(Session, "before_flush", fail_on_update_audit)

try:
    update_data = BusinessDataModel(
        respondent_id=RESPONDENT_ID,
        data={
            "personal_info": {
                "name": "Rollback Update Test",
                "email": "rollback-update@example.com",
            }
        },
    )

    try:
        modify_submission(
            RESPONDENT_ID,
            SUBMISSION_ID,
            update_data,
        )
        print("FAIL: Expected the forced audit failure.")
    except RuntimeError as exc:
        if str(exc) != "TEST: Forced update-audit failure":
            raise
        print("PASS: Update-audit failure was triggered.")

finally:
    event.remove(Session, "before_flush", fail_on_update_audit)

after_data = get_submission_data()
after_audits = get_update_audit_count()

print("Submission data unchanged:", before_data == after_data)
print(f"Update audits: {before_audits} -> {after_audits}")

if before_data == after_data and before_audits == after_audits:
    print("PASS: Update transaction rolled back.")
else:
    print("FAIL: Database state changed. Investigate before continuing.")
