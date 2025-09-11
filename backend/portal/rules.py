"""Form validation and workflow rules, read from ``shared/ticket_rules.json``.

The React frontend imports the same file, so a field that the form accepts is
a field the API accepts, and the buttons the UI shows are exactly the status
changes the API allows. The backend still validates everything: the browser
is not trusted.
"""
import json
import re
from pathlib import Path

RULES_PATH = Path(__file__).resolve().parents[2] / "shared" / "ticket_rules.json"
RULES = json.loads(RULES_PATH.read_text(encoding="utf-8"))
EMAIL = re.compile(r"[^@\s]+@[^@\s]+\.[^@\s]+")


class ValidationError(Exception):
    def __init__(self, errors: dict):
        super().__init__("invalid input")
        self.errors = errors


def check_field(spec: dict, value):
    """Return (clean value, error message or None). Mirrors validateField() in the frontend."""
    if value is None or (isinstance(value, str) and not value.strip()):
        return None, ("is required" if spec.get("required") else None)
    kind = spec["type"]
    if kind == "string":
        if not isinstance(value, str):
            return None, "must be text"
        value = value.strip()
        if len(value) < spec.get("minLength", 0):
            return None, f"must be at least {spec['minLength']} characters"
        if len(value) > spec.get("maxLength", 10**9):
            return None, f"must be at most {spec['maxLength']} characters"
        if spec.get("format") == "email" and not EMAIL.fullmatch(value):
            return None, "must be a valid e-mail address"
    elif kind == "integer":
        if isinstance(value, bool) or not isinstance(value, int):
            return None, "must be a whole number"
    elif kind == "boolean":
        if not isinstance(value, bool):
            return None, "must be true or false"
    if "enum" in spec and value not in spec["enum"]:
        return None, "must be one of: " + ", ".join(spec["enum"])
    return value, None


def validate(form: str, data, partial: bool = False) -> dict:
    schema = RULES["forms"][form]
    if not isinstance(data, dict):
        raise ValidationError({"_form": "expected a JSON object"})
    errors, clean = {}, {}
    for name in data:
        if name not in schema:
            errors[name] = "unknown field"
    for name, spec in schema.items():
        if partial and name not in data:
            continue
        value, err = check_field(spec, data.get(name))
        if err:
            errors[name] = err
        elif value is not None:
            clean[name] = value
    if errors:
        raise ValidationError(errors)
    return clean


def allowed_transitions(status: str, role: str) -> list:
    return [to for to, roles in RULES["transitions"][status].items() if role in roles]
