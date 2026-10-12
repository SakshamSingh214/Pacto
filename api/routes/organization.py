from fastapi import FastAPI,status,HTTPException
from models.request import OrganizationModel
from models.submission import AuditableDataModel,BusinessDataModel
from backend.organization.request import create_request,update_request_status
from backend.organization.respondents import get_respondents,remove_respondent
from backend.organization.submissions import get_respondent_submissions,get_particular_submission, get_submission_status,modify_submission
app=FastAPI()
@app.post("/app/request",status_code=status.HTTP_201_CREATED)
def create_request_route(request: OrganizationModel):
    return create_request(request)
@app.get("/app/respondents")
def fetch_all_respondents():
    return get_respondents()
@app.get("/app/find/{respondent_id}",response_model=list[BusinessDataModel])
def fetch_all_submissions(respondent_id:int):
    return get_respondent_submissions(respondent_id)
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
@app.put("/app/request/{request_id}",status_code=status.HTTP_200_OK)
def update_status(request_id: int, status_update: dict):
    return update_request_status(
        request_id,
        status_update["status"]
    )
@app.put("/app/update/{respondent_id}/{submission_id}",status_code=status.HTTP_200_OK)
def update_submission(respondent_id:int,submission_id:int,submission:BusinessDataModel):
    updated=modify_submission(respondent_id,submission_id,submission)
    if updated is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Submission not found")
    return updated
