from sqlalchemy import select
from sqlalchemy.orm import Session
from database.connection import SessionLocal
from database.orm import Audit, Respondent, Submission,Request,RequestRespondent
from models.respondent import RespondentCreateModel
def get_respondents():
    with SessionLocal() as session:
        respondent_ids = session.scalars(
            select(Respondent.id).order_by(Respondent.id)
        ).all()

        return {"respondents": respondent_ids}
def _remove_respondent(session: Session, respondent_id: int) -> bool:
    respondent = session.get(Respondent, respondent_id)

    if respondent is None:
        return False

    submission_ids = session.scalars(
        select(Submission.id).where(
            Submission.respondent_id == respondent_id
        )
    ).all()

    session.add(
        Audit(
            respondent_id=respondent_id,
            action="RESPONDENT_DELETED",
            reason="Respondent removed by organization",
            details={
                "deleted_respondent_id": respondent_id,
                "deleted_submission_ids": list(submission_ids),
            },
        )
    )

    session.flush()
    session.delete(respondent)
    session.flush()

    return True


def remove_respondent(
    respondent_id: int, *, session: Session | None = None
) -> bool:
    if session is not None:
        return _remove_respondent(session, respondent_id)

    with SessionLocal.begin() as db_session:
        return _remove_respondent(db_session, respondent_id)

def create_respondent(respondent_data: RespondentCreateModel) -> dict:
    name = respondent_data.respondent_name.strip()

    if not name:
        raise ValueError("Respondent name cannot be blank")

    with SessionLocal.begin() as session:
        respondent = Respondent(respondent_name=name)
        session.add(respondent)
        session.flush()

        result = {
            "status": "created",
            "respondent_id": respondent.id,
            "respondent_name": respondent.respondent_name,
        }

    return result
def create_respondent_for_request(
    organization_id: int,
    request_id: int,
    respondent_data: RespondentCreateModel,
) -> dict:
    name = respondent_data.respondent_name.strip()

    if not name:
        raise ValueError("Respondent name cannot be blank")

    with SessionLocal.begin() as session:
        request = session.scalar(
            select(Request)
            .where(
                Request.id == request_id,
                Request.organization_id == organization_id,
            )
            .with_for_update()
        )

        if request is None:
            return {"status": "request_not_found"}

        respondent = Respondent(respondent_name=name)
        session.add(respondent)
        session.flush()

        assignment = RequestRespondent(
            request_id=request_id,
            respondent_id=respondent.id,
        )
        session.add(assignment)
        session.flush()

        return {
            "status": "created",
            "respondent_id": respondent.id,
            "respondent_name": respondent.respondent_name,
            "request_id": request_id,
        }
def get_request_respondents(
    organization_id: int,
    request_id: int,
) -> dict | None:
    with SessionLocal() as session:
        request_exists = session.scalar(
            select(Request.id).where(
                Request.id == request_id,
                Request.organization_id == organization_id,
            )
        )

        if request_exists is None:
            return None

        respondents = session.execute(
            select(Respondent.id, Respondent.respondent_name)
            .join(
                RequestRespondent,
                RequestRespondent.respondent_id == Respondent.id,
            )
            .where(RequestRespondent.request_id == request_id)
            .order_by(Respondent.id)
        ).all()

        return {
            "request_id": request_id,
            "respondents": [
                {
                    "respondent_id": respondent_id,
                    "respondent_name": respondent_name,
                }
                for respondent_id, respondent_name in respondents
            ],
        }
def unassign_respondent(
    organization_id: int,
    request_id: int,
    respondent_id: int,
) -> dict:
    with SessionLocal.begin() as session:
        assignment = session.scalar(
            select(RequestRespondent)
            .join(Request, Request.id == RequestRespondent.request_id)
            .where(
                Request.id == request_id,
                Request.organization_id == organization_id,
                RequestRespondent.respondent_id == respondent_id,
            )
            .with_for_update()
        )

        if assignment is None:
            return {"status": "assignment_not_found"}

        session.add(
            Audit(
                respondent_id=respondent_id,
                action="RESPONDENT_UNASSIGNED",
                reason="Respondent unassigned from request",
                details={
                    "request_id": request_id,
                    "respondent_id": respondent_id,
                    "assignment_id": assignment.id,
                },
            )
        )

        session.delete(assignment)
        session.flush()

        return {
            "status": "unassigned",
            "request_id": request_id,
            "respondent_id": respondent_id,
        }