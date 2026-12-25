
import uuid
import requests

from sqlalchemy import select
from database.connection import SessionLocal
from database.orm import Audit, Request, Respondent, Submission

BASE_URL = "http://127.0.0.1:8000"
RUN_ID = uuid.uuid4().hex[:10]
TIMEOUT = 10

results = []
created_request_id = None
created_respondent_id = None
created_submission_id = None


def check(name, condition, detail=""):
    passed = bool(condition)
    results.append((name, passed, detail))
    print(f"[{'PASS' if passed else 'FAIL'}] {name}"
          + (f" — {detail}" if detail else ""))
    return passed


def call(method, path, expected, **kwargs):
    try:
        response = requests.request(
            method, BASE_URL + path, timeout=TIMEOUT, **kwargs
        )
        try:
            body = response.json()
        except ValueError:
            body = response.text

        check(
            f"{method} {path} -> HTTP {expected}",
            response.status_code == expected,
            f"actual={response.status_code}, body={body}",
        )
        return response, body
    except requests.RequestException as exc:
        check(f"{method} {path}", False, str(exc))
        return None, None


def db_submission(submission_id):
    with SessionLocal() as session:
        return session.get(Submission, submission_id)


def db_audit(action, submission_id=None, respondent_id=None):
    with SessionLocal() as session:
        query = select(Audit).where(Audit.action == action)
        if submission_id is not None:
            query = query.where(Audit.submission_id == submission_id)
        if respondent_id is not None:
            query = query.where(Audit.respondent_id == respondent_id)
        return session.scalars(query.order_by(Audit.id.desc())).first()


print(f"\nPacto integrated diagnostic — run {RUN_ID}")
print(f"Target: {BASE_URL}\n")

try:
    # 1. Confirm the server responds.
    response, _ = call("GET", "/docs", 200)
    if response is None or response.status_code != 200:
        raise RuntimeError("Organization API is not reachable; stopping.")

    # 2. Create a respondent owned by this test run.
    response, body = call(
        "POST",
        "/app/respondents",
        201,
        json={"respondent_name": f"Diagnostic {RUN_ID}"},
    )
    if not response or response.status_code != 201:
        raise RuntimeError("Could not create test respondent.")

    created_respondent_id = body["respondent_id"]

    # 3. Create a request with a real validation contract.
    request_payload = {
        "metadata": {
            "id": 1,
            "organization_id": 1,
            "title": f"Diagnostic {RUN_ID}",
            "description": "Temporary integrated diagnostic request",
            "timestamp": "2026-10-29T00:00:00",
        },
        "fields": {
            "respondent_id": created_respondent_id,
            "personal_info": {"name": {}, "email": {}},
            "file_formats": {},
        },
        "validation": {
            "validation_rules": {
                "name": {
                    "required": True,
                    "type": "string",
                    "min_length": 1,
                },
                "email": {
                    "required": True,
                    "type": "string",
                    "format": "email",
                },
            }
        },
    }

    response, body = call(
        "POST", "/app/request", 201, json=request_payload
    )
    if not response or response.status_code != 201:
        raise RuntimeError("Could not create test request.")

    created_request_id = body["request_id"]

    # 4. Invalid submission must be rejected.
    response, _ = call(
        "POST",
        f"/app/submit/{created_request_id}",
        422,
        json={
            "respondent_id": created_respondent_id,
            "data": {
                "personal_info": {
                    "email": f"{RUN_ID}@example.com"
                }
            },
        },
    )

    # 5. Valid submission must commit.
    response, body = call(
        "POST",
        f"/app/submit/{created_request_id}",
        201,
        json={
            "respondent_id": created_respondent_id,
            "data": {
                "personal_info": {
                    "name": f"Valid {RUN_ID}",
                    "email": f"{RUN_ID}@example.com",
                }
            },
        },
    )
    if not response or response.status_code != 201:
        raise RuntimeError("Valid submission was not created.")

    created_submission_id = body["submission_id"]

    # 6. Verify submission AND creation audit persist in PostgreSQL.
    persisted = db_submission(created_submission_id)
    audit = db_audit(
        "SUBMISSION_CREATED",
        submission_id=created_submission_id,
    )
    check("Submission persisted in PostgreSQL", persisted is not None)
    check("Creation audit persisted", audit is not None)

    # 7. Read/list endpoints.
    call(
        "GET",
        f"/app/find/{created_respondent_id}",
        200,
    )
    response, body = call(
        "GET",
        f"/app/find/{created_respondent_id}/{created_submission_id}",
        200,
    )
    check(
        "Particular submission returned expected name",
        response is not None
        and response.status_code == 200
        and body.get("data", {}).get("personal_info", {}).get("name")
        == f"Valid {RUN_ID}",
    )

    call(
        "GET",
        f"/app/status/{created_respondent_id}/{created_submission_id}",
        200,
    )

    # 8. Invalid update must be rejected without changing data.
    before = db_submission(created_submission_id)
    before_data = before.submission_details if before else None

    call(
        "PUT",
        f"/app/update/{created_respondent_id}/{created_submission_id}",
        422,
        json={
            "respondent_id": created_respondent_id,
            "data": {"personal_info": {"email": "invalid-update@example.com"}},
        },
    )

    after = db_submission(created_submission_id)
    check(
        "Rejected update left data unchanged",
        after is not None and after.submission_details == before_data,
    )

    # 9. Valid update should persist and create an audit.
    response, _ = call(
        "PUT",
        f"/app/update/{created_respondent_id}/{created_submission_id}",
        200,
        json={
            "respondent_id": created_respondent_id,
            "data": {
                "personal_info": {
                    "name": f"Updated {RUN_ID}",
                    "email": f"updated-{RUN_ID}@example.com",
                }
            },
        },
    )
    updated = db_submission(created_submission_id)
    update_audit = db_audit(
        "SUBMISSION_UPDATED",
        submission_id=created_submission_id,
    )
    check(
        "Valid update persisted",
        response is not None
        and response.status_code == 200
        and updated is not None
        and updated.submission_details["personal_info"]["name"]
        == f"Updated {RUN_ID}",
    )
    check("Update audit persisted", update_audit is not None)

    # 10. Request audit history and status lifecycle.
    response, body = call(
        "GET", f"/app/request/{created_request_id}/audit", 200
    )
    check(
        "Request creation appears in audit history",
        response is not None
        and response.status_code == 200
        and any(
            item["action"] == "REQUEST_CREATED"
            for item in body.get("audit_history", [])
        ),
    )

    call(
        "PUT",
        f"/app/request/{created_request_id}",
        200,
        json={"status": "CLOSED"},
    )
    call(
        "POST",
        f"/app/submit/{created_request_id}",
        404,
        json={
            "respondent_id": created_respondent_id,
            "data": {
                "personal_info": {
                    "name": "Closed Request Test",
                    "email": f"closed-{RUN_ID}@example.com",
                }
            },
        },
    )
    call(
        "PUT",
        f"/app/request/{created_request_id}",
        200,
        json={"status": "OPEN"},
    )

finally:
    # Cleanup only the respondent created by this run.
    # Its submissions are deleted by the configured cascade.
    # Historical audits are intentionally retained.
    if created_respondent_id is not None:
        response, _ = call(
            "DELETE", f"/app/remove/{created_respondent_id}", 204
        )

        with SessionLocal() as session:
            respondent = session.get(Respondent, created_respondent_id)
            remaining = session.scalars(
                select(Submission).where(
                    Submission.respondent_id == created_respondent_id
                )
            ).all()
            deletion_audit = session.scalars(
                select(Audit).where(
                    Audit.action == "RESPONDENT_DELETED",
                    Audit.details["deleted_respondent_id"].astext
                    == str(created_respondent_id),
                ).order_by(Audit.id.desc())
            ).first()

            check("Respondent deleted", respondent is None)
            check("Respondent submissions removed", len(remaining) == 0)
            check("Deletion audit retained", deletion_audit is not None)

print("\n" + "=" * 54)
passed = sum(1 for _, ok, _ in results if ok)
failed = len(results) - passed
print(f"FINAL REPORT: {passed} passed, {failed} failed, "
      f"{len(results)} total checks")

if created_request_id is not None:
    print(f"Diagnostic request ID: {created_request_id}")
    print("Note: its request and request-level audit history are retained.")
print("=" * 54)
