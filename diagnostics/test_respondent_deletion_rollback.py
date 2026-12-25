
from sqlalchemy import event, func, select
from sqlalchemy.orm import Session

from database.connection import SessionLocal
from database.orm import Audit, Respondent, Submission
from backend.organization.respondents import remove_respondent

RESPONDENT_ID = 7


def get_state():
    with SessionLocal() as session:
        respondent_exists = session.get(Respondent, RESPONDENT_ID) is not None
        submission_count = session.scalar(
            select(func.count())
            .select_from(Submission)
            .where(Submission.respondent_id == RESPONDENT_ID)
        )
        deletion_audit_count = session.scalar(
            select(func.count())
            .select_from(Audit)
            .where(
                Audit.action == "RESPONDENT_DELETED",
                Audit.details["deleted_respondent_id"].astext
                == str(RESPONDENT_ID),
            )
        )
        return respondent_exists, submission_count, deletion_audit_count


def fail_on_deletion_audit(session, flush_context, instances):
    for obj in session.new:
        if (
            isinstance(obj, Audit)
            and obj.action == "RESPONDENT_DELETED"
        ):
            raise RuntimeError("TEST: Forced deletion-audit failure")


before = get_state()

if not before[0]:
    raise RuntimeError("Respondent 7 does not exist; aborting safely.")

event.listen(Session, "before_flush", fail_on_deletion_audit)

try:
    try:
        remove_respondent(RESPONDENT_ID)
        print("FAIL: Expected the forced audit failure.")
    except RuntimeError as exc:
        if str(exc) != "TEST: Forced deletion-audit failure":
            raise
        print("PASS: Deletion-audit failure was triggered.")
finally:
    event.remove(Session, "before_flush", fail_on_deletion_audit)

after = get_state()

print("Before (respondent exists, submissions, deletion audits):", before)
print("After  (respondent exists, submissions, deletion audits):", after)

if before == after:
    print("PASS: Respondent deletion transaction rolled back.")
else:
    print("FAIL: Database state changed. Investigate before continuing.")
