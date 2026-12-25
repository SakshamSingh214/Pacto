import re
from email_validator import validate_email, EmailNotValidError
def validate_contract(validation_rules: dict) -> tuple[bool, str]:
    if not isinstance(validation_rules, dict):
        return False, "Validation rules must be an object"

    supported_types = {"string", "integer", "number", "boolean"}
    supported_keys = {
        "required",
        "type",
        "format",
        "allowed_values",
        "min",
        "max",
        "min_length",
        "max_length",
    }

    for field, rules in validation_rules.items():
        if not isinstance(field, str) or not field.strip():
            return False, "Rule field names must be non-empty strings"

        if not isinstance(rules, dict):
            return False, f"Rules for {field} must be an object"

        unknown_keys = set(rules) - supported_keys
        if unknown_keys:
            key = sorted(unknown_keys)[0]
            return False, f"{field}.{key} is an unsupported rule"

        if "required" in rules and not isinstance(rules["required"], bool):
            return False, f"{field}.required must be a boolean"

        if "type" in rules:
            expected_type = rules["type"]
            if not isinstance(expected_type, str) or expected_type not in supported_types:
                return False, f"{field}.type is unsupported"

        if "format" in rules:
            value_format = rules["format"]
            if value_format != "email":
                return False, f"{field}.format is unsupported"

            if rules.get("type", "string") != "string":
                return False, f"{field}.format=email requires type=string"

        if "allowed_values" in rules:
            allowed = rules["allowed_values"]
            if not isinstance(allowed, list) or not allowed:
                return False, f"{field}.allowed_values must be a non-empty list"

            if any(isinstance(item, (dict, list)) for item in allowed):
                return False, f"{field}.allowed_values must contain scalar values"

        for key in ("min", "max"):
            if key in rules:
                value = rules[key]
                if isinstance(value, bool) or not isinstance(value, (int, float)):
                    return False, f"{field}.{key} must be numeric"

        for key in ("min_length", "max_length"):
            if key in rules:
                value = rules[key]
                if (
                    isinstance(value, bool)
                    or not isinstance(value, int)
                    or value < 0
                ):
                    return False, f"{field}.{key} must be a non-negative integer"

        if "min" in rules or "max" in rules:
            if rules.get("type") not in {"integer", "number"}:
                return False, f"{field}.min/max requires type=integer or type=number"

        if "min_length" in rules or "max_length" in rules:
            if rules.get("type") != "string":
                return False, f"{field}.min_length/max_length requires type=string"

        if "min" in rules and "max" in rules:
            if rules["min"] > rules["max"]:
                return False, f"{field}.min cannot exceed max"

        if "min_length" in rules and "max_length" in rules:
            if rules["min_length"] > rules["max_length"]:
                return False, f"{field}.min_length cannot exceed max_length"

    return True, "Validation contract accepted"
def validate_submission(
    data: dict,
    validation_rules: dict,
) -> tuple[bool, str]:
    if not isinstance(data, dict):
        return False, "Submission data must be an object"
    contract_valid, contract_outcome = validate_contract(validation_rules)
    if not contract_valid:
        return False, f"Invalid validation contract: {contract_outcome}"
    personal_info = data.get("personal_info", {})

    if not isinstance(personal_info, dict):
        return False, "personal_info must be an object"

    for field, rules in validation_rules.items():
        value = personal_info.get(field)

        if rules.get("required") and value is None:
            return False, f"{field} is required"

        if value is None:
            continue

        expected_type = rules.get("type")

        if expected_type == "string" and not isinstance(value, str):
            return False, f"{field} must be a string"

        if expected_type == "integer":
            # bool is a subclass of int in Python, so reject it explicitly.
            if isinstance(value, bool) or not isinstance(value, int):
                return False, f"{field} must be an integer"

        if expected_type == "number":
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                return False, f"{field} must be a number"

        if expected_type == "boolean" and not isinstance(value, bool):
            return False, f"{field} must be a boolean"

        if "allowed_values" in rules:
            if value not in rules["allowed_values"]:
                return False, (
                    f"{field} must be one of {rules['allowed_values']}"
                )

        if "min_length" in rules:
            if not isinstance(value, str):
                return False, f"{field} must be a string for length validation"
            if len(value) < rules["min_length"]:
                return False, f"{field} must be at least {rules['min_length']} characters"

        if "max_length" in rules:
            if not isinstance(value, str):
                return False, f"{field} must be a string for length validation"
            if len(value) > rules["max_length"]:
                return False, f"{field} must be at most {rules['max_length']} characters"

        if rules.get("format") == "email":
            if not isinstance(value, str):
                return False, f"{field} must be a valid email"
            try:
                validate_email(value, check_deliverability=False)
            except EmailNotValidError:
                return False, f"{field} must be a valid email"

        if "min" in rules:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                return False, f"{field} must be numeric for minimum validation"
            if value < rules["min"]:
                return False, f"{field} must be at least {rules['min']}"

        if "max" in rules:
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                return False, f"{field} must be numeric for maximum validation"
            if value > rules["max"]:
                return False, f"{field} must be at most {rules['max']}"

    return True, "Submission accepted"
