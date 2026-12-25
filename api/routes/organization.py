from fastapi import FastAPI,status,HTTPException,Depends
from models.request import OrganizationModel
from models.submission import AuditableDataModel,BusinessDataModel
from backend.organization.request import create_request,update_request_status,get_request_audit_history,update_request_deadline
from backend.organization.respondents import get_respondents,remove_respondent,create_respondent_for_request
from backend.organization.submissions import get_organization_submissions,get_particular_submission, get_submission_status,modify_submission, create_submission,get_respondent_completion,get_request_progress
from models.respondent import RespondentCreateModel
from backend.organization.respondents import (
    create_respondent,
    remove_respondent,
    get_request_respondents,
    unassign_respondent
)
from models.status import RequestStatusUpdateModel
from models.request import OrganizationModel,ContractAmendmentModel,RequestDeadlineUpdateModel
from backend.organization.request import amend_request_contract
from backend.organization.request import get_request_deadline_status
from backend.organization.notifications import generate_deadline_notifications
from backend.organization.notification_inbox import (
    get_organization_notifications,
    get_respondent_notifications,
    mark_notification_read,
)
from backend.organization.organizations import create_organization
from api.routes.auth import router as auth_router
from database.orm.user import User
from backend.auth.dependencies import get_current_user,get_current_organization_membership
from database.orm.organization_membership import OrganizationMembership
from models.membership import MembershipCreateModel, MembershipRoleUpdateModel
from backend.organization.membership import (
    add_organization_member,
    update_organization_member_role,
    remove_organization_member,
)
app=FastAPI()
app.include_router(auth_router)
@app.get("/auth/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": current_user.id,
        "email": current_user.email,
        "is_active": current_user.is_active,
    }
@app.post( "/app/organizations/{organization_id}/requests",status_code=status.HTTP_201_CREATED)
def create_request_route(organization_id: int,
    request: OrganizationModel,
    current_user: User = Depends(get_current_user),
    membership: OrganizationMembership = Depends(
        get_current_organization_membership)):
    if membership.role not in {"OWNER", "ADMIN"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions",
        )
    try:
        return create_request(request,organization_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        ) from exc
@app.get(
    "/app/organizations/{organization_id}/requests/{request_id}/respondents"
)
def fetch_request_respondents(
    organization_id: int,
    request_id: int,
    current_user: User = Depends(get_current_user),
    membership: OrganizationMembership = Depends(
        get_current_organization_membership
    ),
):
    result = get_request_respondents(organization_id, request_id)

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Request not found in this organization",
        )

    return result
@app.get(
    "/app/organizations/{organization_id}/submissions",
    response_model=list[BusinessDataModel],
)
def fetch_organization_submissions(
    organization_id: int,
    current_user: User = Depends(get_current_user),
    membership: OrganizationMembership = Depends(
        get_current_organization_membership
    ),
):
    if membership.role not in {"OWNER", "ADMIN", "MEMBER"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions",
        )

    return get_organization_submissions(
        organization_id,
        current_user.id,
        membership.role,
    )
@app.get("/app/find/{respondent_id}/{submission_id}",response_model=BusinessDataModel)
def fetch_particular_submission(respondent_id:int,submission_id:int):
    submission=get_particular_submission(respondent_id,submission_id)
    if submission is None:
           raise HTTPException(
               status_code=status.HTTP_404_NOT_FOUND,
               detail="Submission not found"
           )
    return submission
@app.get("/app/status/{respondent_id}/{submission_id}",response_model=AuditableDataModel)
def fetch_submission_status(respondent_id:int,submission_id:int):
    audit=get_submission_status(respondent_id,submission_id)
    if audit is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Submission not found")
    return audit
@app.delete("/app/remove/{respondent_id}",status_code=status.HTTP_204_NO_CONTENT)
def delete_respondent(respondent_id:int):
    removed = remove_respondent(respondent_id)
    if not removed:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Respondent not found"
        )

@app.put("/app/request/{request_id}", status_code=status.HTTP_200_OK)
def update_status(
    request_id: int,
    status_update: RequestStatusUpdateModel,
):
    result = update_request_status(
        request_id,
        status_update.status,
    )

    if result["status"] == "failed":
        if result["outcome"] == "Request not found":
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Request not found",
            )

        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=result["outcome"],
        )

    return result

@app.put(
    "/app/update/{respondent_id}/{submission_id}",
    status_code=status.HTTP_200_OK,
)
def update_submission(
    respondent_id: int,
    submission_id: int,
    submission: BusinessDataModel,
):
    updated = modify_submission(
        respondent_id,
        submission_id,
        submission,
    )

    if updated is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Submission not found",
        )

    if updated["status"] == "failed":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=updated["outcome"],
        )
    return updated
@app.post("/app/submit/{request_id}", status_code=status.HTTP_201_CREATED)
def create_submission_route(
    request_id: int,
    submission: BusinessDataModel,
    current_user:User=Depends(get_current_user)
):
    result = create_submission(request_id, submission,current_user.id)
    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Respondent or open request not found",
        )
    if result["status"] == "forbidden":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You cannot submit as this respondent",
        )
    if result["status"] == "failed":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=result["outcome"],
        )
    return result
@app.post(
    "/app/organizations/{organization_id}/requests/{request_id}/respondents",
    status_code=status.HTTP_201_CREATED,
)
def create_respondent_route(
    organization_id: int,
    request_id: int,
    respondent: RespondentCreateModel,
    current_user: User = Depends(get_current_user),
    membership: OrganizationMembership = Depends(
        get_current_organization_membership
    ),
):
    if membership.role not in {"OWNER", "ADMIN"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions",
        )

    result = create_respondent_for_request(
        organization_id,
        request_id,
        respondent,
    )

    if result["status"] == "request_not_found":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Request not found in this organization",
        )

    return result

@app.get("/app/request/{request_id}/audit")
def fetch_request_audit_history(request_id: int):
    history = get_request_audit_history(request_id)

    if history is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Request not found",
        )

    return {
        "request_id": request_id,
        "audit_history": history,
    }

@app.patch(
    "/app/request/{request_id}/contract",
    status_code=status.HTTP_200_OK,
)
def amend_request_contract_route(
    request_id: int,
    amendment: ContractAmendmentModel,
):
    result = amend_request_contract(request_id, amendment)

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Request not found",
        )

    if result["status"] == "failed":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=result["outcome"],
        )

    return result
@app.get("/app/request/{request_id}/respondents/{respondent_id}/completion")
def fetch_respondent_completion(
    request_id: int,
    respondent_id: int,
):
    result = get_respondent_completion(
        request_id,
        respondent_id,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Request or respondent not found",
        )

    return result

@app.get("/app/request/{request_id}/progress")
def fetch_request_progress(request_id: int):
    result = get_request_progress(request_id)

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Request not found",
        )

    return result

@app.patch("/app/request/{request_id}/deadline")
def update_request_deadline_route(
    request_id: int,
    deadline_update: RequestDeadlineUpdateModel,
):
    result = update_request_deadline(
        request_id,
        deadline_update,
    )

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Request not found",
        )

    if result["status"] == "failed":
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=result["outcome"],
        )

    return result
@app.get("/app/request/{request_id}/deadline-status")
def fetch_request_deadline_status(request_id: int):
    result = get_request_deadline_status(request_id)

    if result is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Request not found",
        )

    return result
@app.post("/app/notifications/generate")
def generate_notifications():
    return generate_deadline_notifications()
@app.get("/app/notifications/organization/{organization_id}")
def organization_inbox(organization_id: int, limit: int = 20, offset: int = 0):
    return get_organization_notifications(organization_id, limit, offset)
@app.get("/app/notifications/respondent/{respondent_id}")
def respondent_inbox(respondent_id: int, limit: int = 20, offset: int = 0):
    return get_respondent_notifications(respondent_id, limit, offset)
@app.patch("/app/notifications/{notification_id}/read")
def read_notification(
    notification_id: int,
    recipient_type: str,
    recipient_id: int,
):
    updated = mark_notification_read(
        notification_id,
        recipient_type=recipient_type,
        recipient_id=recipient_id,
    )
    return {"status": "updated" if updated else "not_found"}
@app.post("/app/organizations", status_code=status.HTTP_201_CREATED)
def create_organization_route(name: str,current_user:User=Depends(get_current_user)):
    try:
        return create_organization(name,current_user.id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(exc),
        )
@app.get("/app/organizations/{organization_id}/access")
def check_organization_access(
    membership: OrganizationMembership = Depends(
        get_current_organization_membership
    ),
):
    return {
        "organization_id": membership.organization_id,
        "role": membership.role,
        "membership_id": membership.id,
    }
@app.post(
    "/app/organizations/{organization_id}/members",
    status_code=status.HTTP_201_CREATED,
)
def add_member_route(
    organization_id: int,
    membership: MembershipCreateModel,
    current_user: User = Depends(get_current_user),
):
    result = add_organization_member(
        actor_user_id=current_user.id,
        organization_id=organization_id,
        target_user_id=membership.user_id,
        target_role=membership.role,
    )

    if result["status"] == "created":
        return result

    if result["status"] == "reactivated":
        return result

    if result["status"] == "user_not_found":
        raise HTTPException(status_code=404, detail="User not found")

    if result["status"] == "forbidden":
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    if result["status"] == "already_member":
        raise HTTPException(status_code=409, detail="User is already a member")

    raise HTTPException(status_code=400, detail="Invalid membership operation")
@app.patch(
    "/app/organizations/{organization_id}/members/{target_user_id}",
    status_code=status.HTTP_200_OK,
)
def update_member_route(
    organization_id: int,
    target_user_id: int,
    membership: MembershipRoleUpdateModel,
    current_user: User = Depends(get_current_user),
):
    result = update_organization_member_role(
        actor_user_id=current_user.id,
        organization_id=organization_id,
        target_user_id=target_user_id,
        new_role=membership.role,
    )

    if result["status"] == "updated":
        return result
    if result["status"] == "membership_not_found":
        raise HTTPException(status_code=404, detail="Membership not found")
    if result["status"] == "forbidden":
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    raise HTTPException(status_code=400, detail="Invalid membership operation")
@app.delete(
    "/app/organizations/{organization_id}/members/{target_user_id}",
    status_code=status.HTTP_204_NO_CONTENT,
)
def remove_member_route(
    organization_id: int,
    target_user_id: int,
    current_user: User = Depends(get_current_user),
):
    result = remove_organization_member(
        actor_user_id=current_user.id,
        organization_id=organization_id,
        target_user_id=target_user_id,
    )

    if result["status"] == "removed":
        return None
    if result["status"] == "membership_not_found":
        raise HTTPException(status_code=404, detail="Membership not found")
    if result["status"] == "forbidden":
        raise HTTPException(status_code=403, detail="Insufficient permissions")

    raise HTTPException(status_code=400, detail="Invalid membership operation")
@app.delete(
    "/app/organizations/{organization_id}/requests/{request_id}/respondents/{respondent_id}"
)
def unassign_respondent_route(
    organization_id: int,
    request_id: int,
    respondent_id: int,
    current_user: User = Depends(get_current_user),
    membership: OrganizationMembership = Depends(
        get_current_organization_membership
    ),
):
    if membership.role not in {"OWNER", "ADMIN"}:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions",
        )

    result = unassign_respondent(
        organization_id,
        request_id,
        respondent_id,
    )

    if result["status"] == "assignment_not_found":
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Assignment not found",
        )

    return result