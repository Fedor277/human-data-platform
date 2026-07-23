from app.services.quality import calculate_quality_score, validate_annotation

SCHEMA = {"fields": [
    {"name": "label", "type": "enum", "required": True, "options": ["a", "b"]},
    {"name": "summary", "type": "text", "required": True},
]}


def test_annotation_validation():
    assert validate_annotation({"label": "a", "summary": "ok"}, SCHEMA) == []
    assert validate_annotation({"label": "x"}, SCHEMA) == ["Invalid option for label", "Missing required field: summary"]


def test_quality_score():
    assert calculate_quality_score({"label": "a"}, SCHEMA) == 0.5
