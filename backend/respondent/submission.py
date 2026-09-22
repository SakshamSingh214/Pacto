from models.submission import BusinessDataModel,AuditableDataModel
REQUEST_CONTRACT = {
    "fields": {
        "personal_info": {
            "name": "text",
            "email": "email",
            "phone": "text",
            "address": "text",
            "age": "integer",
            "status": "text"
        },
        "files": {
            "documents": ["pdf", "docx", "txt"],
            "images": ["png", "jpg", "jpeg"],
            "spreadsheets": ["xlsx", "csv"]
        }
    },

    "validation_rules": {
        "name": {
            "required": True,
            "type": "string",
            "min_length": 1,
            "max_length": 100
        },
        "email": {
            "required": True,
            "type": "string",
            "format": "email"
        },
        "age": {
            "required": True,
            "type": "integer",
            "min": 18,
            "max": 100
        },
        "status": {
            "required": True,
            "type": "string",
            "allowed_values": [
                "student",
                "employed",
                "self-employed"
            ]
        }
    }
}
def validate_submission(data: dict) -> tuple[bool, str]:
    personal_info = data.get("personal_info", {})

    for field, rules in REQUEST_CONTRACT['validation_rules'].items():
        value=personal_info.get(field)
        if rules.get("required") and value is None:
            return False, f"{field} is required"
        if value is None:
            continue
        expected_type = rules.get("type")
        if expected_type == "string" and not isinstance(value, str):
            return False, f"{field} must be a string"
        if expected_type == "integer" and not isinstance(value, int):
            return False, f"{field} must be an integer"
        if "allowed_values" in rules:
            if value not in rules["allowed_values"]:
                return False, (
            f"{field} must be one of "
            f"{rules['allowed_values']}"
        )
        if "min_length" in rules and len(value) < rules["min_length"]:
            return False, f"{field} must be at least {rules['min_length']} characters"
        if "max_length" in rules and len(value) > rules["max_length"]:
            return False, f"{field} must be at most {rules['max_length']} characters"
        if rules.get("format") == "email":
            if "@" not in value:
                return False, f"{field} must be a valid email"
        if "min" in rules and value<rules["min"]:
            return False, f"{field} must be at least {rules['min']}"
        if "max" in rules and value>rules["max"]:
            return False, f"{field} must be at most {rules['max']}"
    return True, "Submission accepted"
def submit_data(submission: BusinessDataModel):
    valid, outcome = validate_submission(submission.data)

    if not valid:
        return AuditableDataModel(
            respondent_id=submission.respondent_id,
            submission_id=0,
            timestamp="",
            status="failed",
            outcome=outcome
        )

    return {
        "status": "created",
        "respondent_id": submission.respondent_id,
        "data": submission.data
    }