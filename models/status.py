
from typing import Literal
from pydantic import BaseModel
class RequestStatusUpdateModel(BaseModel):
    status: Literal["OPEN", "CLOSED"]
