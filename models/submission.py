from pydantic import BaseModel
class BusinessDataModel(BaseModel):
    respondent_id: int
    data: dict
class AuditableDataModel(BaseModel):
    respondent_id:int
    submission_id:int
    timestamp:str
    status:str
    outcome:str