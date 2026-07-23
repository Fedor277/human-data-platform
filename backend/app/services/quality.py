from __future__ import annotations
from typing import Any


def validate_annotation(payload: dict[str, Any], schema: dict[str, Any]) -> list[str]:
    errors: list[str] = []
    for field in schema.get("fields", []):
        name = field.get("name")
        if field.get("required") and name not in payload:
            errors.append(f"Missing required field: {name}")
            continue
        if name not in payload:
            continue
        value = payload[name]
        kind = field.get("type")
        if kind == "enum" and value not in field.get("options", []):
            errors.append(f"Invalid option for {name}")
        if kind == "number" and not isinstance(value, (int, float)):
            errors.append(f"{name} must be numeric")
        if kind == "boolean" and not isinstance(value, bool):
            errors.append(f"{name} must be boolean")
        if kind == "text" and not isinstance(value, str):
            errors.append(f"{name} must be text")
    return errors


def calculate_quality_score(payload: dict[str, Any], schema: dict[str, Any]) -> float:
    fields = schema.get("fields", [])
    if not fields:
        return 1.0
    completed = sum(1 for field in fields if field.get("name") in payload and payload[field["name"]] not in (None, "", []))
    return round(completed / len(fields), 4)
