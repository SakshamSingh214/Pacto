
from typing import Literal

from pydantic import BaseModel


class MembershipCreateModel(BaseModel):
    user_id: int
    role: Literal["ADMIN", "MEMBER"]


class MembershipRoleUpdateModel(BaseModel):
    role: Literal["ADMIN", "MEMBER"]
