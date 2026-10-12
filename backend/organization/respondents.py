from backend.organization.submissions import SUBMISSIONS 
RESPONDENTS = [5001, 5002, 5003]
def get_respondents():
    return {
        "respondents":RESPONDENTS
    }
def remove_respondent(respondent_id:int)->bool:
    if respondent_id not in RESPONDENTS:
        return False
    RESPONDENTS.remove(respondent_id)
    SUBMISSIONS[:]=[
        record
        for record in SUBMISSIONS
        if record["submission"].respondent_id!=respondent_id
    ]
    return True