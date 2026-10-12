from models.submission import BusinessDataModel, AuditableDataModel
SUBMISSIONS = [
    {
        "submission_id": 1001,
        "submission": BusinessDataModel(
            respondent_id=5001,
            data={
                "name": "Alex Morgan",
                "email": "alex@example.com"
            }
        )
    },
    {
        "submission_id": 1002,
        "submission": BusinessDataModel(
            respondent_id=5001,
            data={
                "name": "Alex Morgan",
                "email": "alex@example.com",
                "documents": ["resume.pdf"]
            }
        )
    },
    {
        "submission_id": 1003,
        "submission": BusinessDataModel(
            respondent_id=5002,
            data={
                "name": "Sam Taylor",
                "email": "sam@example.com"
            }
        )
    }
]

def get_respondent_submissions(respondent_id: int):
    return [
        submission["submission"]
        for submission in SUBMISSIONS
        if submission["submission"].respondent_id == respondent_id
    ]
def get_particular_submission(respondent_id:int,submission_id:int):
    for submission in SUBMISSIONS:
        particular=submission["submission"]
        if(
            particular.respondent_id==respondent_id
            and submission["submission_id"]==submission_id
        ):
            return particular
    return None
def get_submission_status(
    respondent_id: int,
    submission_id: int
):
    for record in SUBMISSIONS:
        submission = record["submission"]

        if (
            submission.respondent_id == respondent_id
            and record["submission_id"] == submission_id
        ):
            return AuditableDataModel(
                respondent_id=respondent_id,
                submission_id=submission_id,
                timestamp="2026-09-17T19:00:00",
                status="success",
                outcome="Submission accepted"
            )

    return None

def modify_submission(
    respondent_id: int,
    submission_id: int,
    updated_data: BusinessDataModel
):
    for record in SUBMISSIONS:
        submission = record["submission"]

        if (
            submission.respondent_id == respondent_id
            and record["submission_id"] == submission_id
        ):
            record["submission"] = updated_data
            return {
                "status": "updated",
                "respondent_id": respondent_id,
                "submission_id": submission_id,
                "data": updated_data.data
            }

    return None
