
from sqlalchemy import text

from database.connection import SessionLocal
from database.orm import Audit, Request, Respondent, Submission
from backend.organization.respondents import remove_respondent


def test_respondent_deletion_preserves_audit():
    with SessionLocal() as session:
        transaction = session.begin()

        try:
            request = Request(
                request_title="Deletion Test",
                request_description="Temporary integration test",
                status="OPEN",
                fields={"name": "text"},
                validation_rules={"name": {"required": True}},
            )
            respondent = Respondent(
                respondent_name="Temporary Respondent"
            )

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

            assert remove_respondent(
                respondent_id, session=session
            ) is True

            respondent_exists = session.execute(
                text("""
                    SELECT EXISTS (
                        SELECT 1 FROM respondents WHERE id = :id
                    )
                """),
                {"id": respondent_id},
            ).scalar_one()

            submission_exists = session.execute(
                text("""
                    SELECT EXISTS (
                        SELECT 1 FROM submissions WHERE id = :id
                    )
                """),
                {"id": submission_id},
            ).scalar_one()

            audit = session.execute(
                text("""
                    SELECT respondent_id, submission_id, details
                    FROM audits
                    WHERE action = 'RESPONDENT_DELETED'
                      AND details->>'deleted_respondent_id' = :id
                """),
                {"id": str(respondent_id)},
            ).one_or_none()

            assert not respondent_exists
            assert not submission_exists
            assert audit is not None
            assert audit.respondent_id is None
            assert audit.submission_id is None
            assert audit.details["deleted_submission_ids"] == [
                submission_id
            ]

            print("Deletion and audit-retention test passed.")

        finally:
            transaction.rollback()


if __name__ == "__main__":
    test_respondent_deletion_preserves_audit()
