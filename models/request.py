from pydantic import BaseModel
class MetadataModel(BaseModel):
    id:int
    organization_id:int
    title:str
    description:str
    timestamp:str
class FieldModel(BaseModel):
    respondent_id:int
    personal_info:dict
    file_formats:dict
class ValidationModel(BaseModel):
    validation_rules:dict
class OrganizationModel(BaseModel):
    metadata:MetadataModel
    fields:FieldModel
    validation:ValidationModel