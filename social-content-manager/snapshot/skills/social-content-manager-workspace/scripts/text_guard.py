"""Verify the exact text of locked fields. Input JSON: reference and candidate maps."""
import json
import sys


def compare(reference, candidate):
    if not isinstance(reference, dict) or not reference or not isinstance(candidate, dict):
        raise ValueError("Expected a nonempty reference and a candidate object")
    if any(not isinstance(value, str) for value in reference.values()):
        raise ValueError("Reference values must be text")
    return {key: ("missing" if key not in candidate else "changed")
            for key, value in reference.items() if candidate.get(key) != value}


if __name__ == "__main__":
    data = json.load(sys.stdin)
    mismatches = compare(data["reference"], data["candidate"])
    print(json.dumps(mismatches, ensure_ascii=False))
    sys.exit(1 if mismatches else 0)
