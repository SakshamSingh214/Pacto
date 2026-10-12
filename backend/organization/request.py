from models.request import OrganizationModel
from fastapi import status
from models.submission import BusinessDataModel
def create_request(request: OrganizationModel):
    return {
        "status": "created",
        "request_id": request.metadata.id
    }
def update_request_status(request_id: int, new_status: str):
    if new_status not in ["ACTIVE", "CLOSED"]:
        return {
            "request_id": request_id,
            "status": "failed",
            "outcome": "Invalid request status"
        }

    return {
        "request_id": request_id,
        "status": new_status
    }