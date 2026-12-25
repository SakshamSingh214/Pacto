
from pydantic import BaseModel, Field
class RespondentCreateModel(BaseModel):
    respondent_name: str = Field(min_length=1, max_length=200)
