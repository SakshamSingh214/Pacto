from fastapi import FastAPI,status
from models.request import OrganizationModel
from models.submission import AuditableDataModel,BusinessDataModel
app=FastAPI()
@app.post("/app/request",status_code=status.HTTP_201_CREATED)
def create_request(request:OrganizationModel):
    return {"status":"created"}
@app.get("/app/respondents")
def fetch_all_respondents():
    return {
        "respondents": [5001, 5002, 5003]
    }
@app.get("/app/find/{respondent_id}",response_model=list[BusinessDataModel])
def fetch_all_submissions(respondent_id:int):
        return [
        BusinessDataModel(
            respondent_id=respondent_id,
            data={
                "name": "Alex Morgan",
                "email": "alex@example.com"
            }
        ),
        BusinessDataModel(
            respondent_id=respondent_id,
            data={
                "name": "Alex Morgan",
                "email": "alex@example.com",
                "documents": ["resume.pdf"]
            }
        )
    ]
@app.get("/app/find/{respondent_id}/{submission_id}",response_model=BusinessDataModel)
def fetch_particular_submission(respondent_id:int,submission_id:int):
    return BusinessDataModel(
        respondent_id=respondent_id,
        data={
            "submission_id": submission_id,
            "name": "Alex Morgan",
            "email": "alex@example.com"
        }
    )
@app.get("/app/status/{respondent_id}/{submission_id}",response_model=AuditableDataModel)
def fetch_submission_status(respondent_id:int,submission_id:int):
    return AuditableDataModel(
        respondent_id=respondent_id,
        submission_id=submission_id,
        timestamp="2026-09-17T19:00:00",
        status="success",
        outcome="Submission accepted"
    )
@app.delete("/app/remove/{respondent_id}",status_code=status.HTTP_204_NO_CONTENT)
def remove_respondent(respondent_id:int):
    return
@app.put("/app/request/{request_id}",status_code=status.HTTP_200_OK)
def update_status(request_id:int,status_update:dict):
    return {
        "request_id": request_id,
        "status": status_update["status"]
    }
@app.put("/app/update/{respondent_id}/{submission_id}",status_code=status.HTTP_200_OK)
def update_submission(respondent_id:int,submission_id:int,submission:BusinessDataModel):
    return {
        "status": "updated",
        "respondent_id": respondent_id,
        "submission_id": submission_id,
        "data": submission.data
    }