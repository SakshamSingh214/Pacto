
from sqlalchemy import event, func, select
from sqlalchemy.orm import Session

from database.connection import SessionLocal
from database.orm import Audit, Request
from backend.organization.request import update_request_status

REQUEST_ID = 9


def get_status():
    with SessionLocal() as session:
        request = session.get(Request, REQUEST_ID)
        if request is None:
            raise RuntimeError(f"Request {REQUEST_ID} does not exist")
        return request.status


def get_status_audit_count():
    with SessionLocal() as session:
        return session.scalar(
            select(func.count())
            .select_from(Audit)
            .where(
                Audit.action == "REQUEST_STATUS_CHANGED",
                Audit.details["request_id"].astext == str(REQUEST_ID),
            )
        )


def fail_on_status_audit(session, flush_context, instances):
    for obj in session.new:
        if (
            isinstance(obj, Audit)
            and obj.action == "REQUEST_STATUS_CHANGED"
        ):
            raise RuntimeError("TEST: Forced status-audit failure")


before_status = get_status()
before_audits = get_status_audit_count()

# Choose the opposite status so a real change is attempted.
target_status = "CLOSED" if before_status == "OPEN" else "OPEN"

event.listen(Session, "before_flush", fail_on_status_audit)

try:
    try:
        update_request_status(REQUEST_ID, target_status)
        print("FAIL: Expected the forced audit failure.")
    except RuntimeError as exc:
        if str(exc) != "TEST: Forced status-audit failure":
            raise
        print("PASS: Status-audit failure was triggered.")
finally:
    event.remove(Session, "before_flush", fail_on_status_audit)

after_status = get_status()
after_audits = get_status_audit_count()

print(f"Request status: {before_status} -> {after_status}")
print(f"Status audits: {before_audits} -> {after_audits}")

if before_status == after_status and before_audits == after_audits:
    print("PASS: Request status transaction rolled back.")
else:
    print("FAIL: Database state changed. Investigate before continuing.")
