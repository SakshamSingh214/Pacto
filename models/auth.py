from pydantic import BaseModel, EmailStr, Field


class RegisterModel(BaseModel):
    email: EmailStr
    password: str = Field(min_length=12, max_length=128)


class UserResponseModel(BaseModel):
    id: int
    email: EmailStr
    is_active: bool

    model_config = {"from_attributes": True}
class LoginModel(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)