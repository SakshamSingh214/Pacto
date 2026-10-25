
from sqlalchemy import select
from sqlalchemy import text
from database.connection import SessionLocal
from database.orm import Request, Respondent, Submission, Audit


def test_respondent_deletion_preserves_audit():
    with SessionLocal.begin() as session:
        request = Request(
            request_title="Deletion Test",
            request_description="Temporary integration test",
            status="OPEN",
            fields={"name": "text"},
            validation_rules={"name": {"required": True}},
        )
        respondent = Respondent(respondent_name="Temporary Respondent")

        session.add_all([request, respondent])
        session.flush()

        submission = Submission(
            respondent_id=respondent.id,
            request_id=request.id,
            submission_details={"name": "Test User"},
        )
        session.add(submission)
        session.flush()

        respondent_id = respondent.id
        submission_id = submission.id

        session.add(
            Audit(
                respondent_id=respondent_id,
                submission_id=submission_id,
                action="RESPONDENT_DELETED",
                reason="Testing retention",
                details={
                    "deleted_respondent_id": respondent_id,
                    "deleted_submission_ids": [submission_id],
                },
            )
        )
        session.flush()

        # Delete the respondent; PostgreSQL should cascade to submissions
        # and set the audit foreign keys to NULL.
        session.delete(respondent)
        session.flush()

        audit = session.scalar(
            select(Audit).where(
                Audit.action == "RESPONDENT_DELETED",
                Audit.details["deleted_respondent_id"].as_integer()
                == respondent_id,
            )
        )

        assert session.get(Respondent, respondent_id) is None
        submission_exists = session.execute(
        text("""
        SELECT EXISTS (
            SELECT 1
            FROM submissions
            WHERE id = :submission_id
        )
        """),
        {"submission_id": submission_id},
        ).scalar_one()
        assert not submission_exists, "Submission still exists in the database"
        assert audit is not None
        assert audit.respondent_id is None
        assert audit.submission_id is None
        assert audit.details["deleted_submission_ids"] == [submission_id]


if __name__ == "__main__":
    test_respondent_deletion_preserves_audit()
    print("Deletion and audit-retention test passed.")
