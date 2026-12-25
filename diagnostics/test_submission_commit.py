
from sqlalchemy import select

from database.connection import SessionLocal
from database.orm import Audit, Submission
from models.submission import BusinessDataModel
from backend.organization.submissions import create_submission

RESPONDENT_ID = 7
REQUEST_ID = 9
MARKER = "commit-test-20261028"


# Baseline: the marker must not already exist.
with SessionLocal() as session:
    existing = session.scalar(
        select(Submission).where(
            Submission.request_id == REQUEST_ID,
            Submission.respondent_id == RESPONDENT_ID,
            Submission.submission_details["test_marker"].astext == MARKER,
        )
    )

if existing is not None:
    raise RuntimeError(
        "Test marker already exists. Change MARKER before rerunning."
    )


payload = BusinessDataModel(
    respondent_id=RESPONDENT_ID,
    data={
        "personal_info": {"name": "Commit Test"},
        "test_marker": MARKER,
    },
)

result = create_submission(REQUEST_ID, payload)
print("Create result:", result)

if not isinstance(result, dict) or result.get("status") != "created":
    raise RuntimeError(f"Submission was not created successfully: {result}")


submission_id = result["submission_id"]

# Verify persistence from a NEW session after create_submission returns.
with SessionLocal() as session:
    persisted_submission = session.scalar(
        select(Submission).where(Submission.id == submission_id)
    )

    persisted_audit = session.scalar(
        select(Audit).where(
            Audit.action == "SUBMISSION_CREATED",
            Audit.respondent_id == RESPONDENT_ID,
            Audit.submission_id == submission_id,
        )
    )

    print("Submission persisted:", persisted_submission is not None)
    print("Submission ID:", submission_id)
    print("Creation audit persisted:", persisted_audit is not None)

    if persisted_submission is not None:
        print("Stored marker:",
              persisted_submission.submission_details.get("test_marker"))

if persisted_submission is not None and persisted_audit is not None:
    print("PASS: Submission and creation audit committed.")
else:
    print("FAIL: Submission and audit were not both found after commit.")
