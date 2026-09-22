from fastapi import FastAPI, status
from models.submission import BusinessDataModel
from backend.respondent.submission import submit_data
app = FastAPI()
@app.post("/app/submit", status_code=status.HTTP_201_CREATED)
def submit_request(submission: BusinessDataModel):
    return submit_data(submission)