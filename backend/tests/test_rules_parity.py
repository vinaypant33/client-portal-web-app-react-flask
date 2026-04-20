import json

from portal.rules import RULES_PATH, check_field


def test_backend_validator_matches_shared_parity_cases():
    cases = json.loads((RULES_PATH.parent / "validation_parity.json").read_text())["cases"]
    for case in cases:
        _, error = check_field(case["spec"], case["value"])
        assert error == case["error"], case
