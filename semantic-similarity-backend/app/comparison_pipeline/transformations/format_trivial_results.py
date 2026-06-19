from app.model.MatchedKey import DataType


def _format_output(detail, key, index, model):
    """Build a default (empty) result template depending on `detail` (return shape varies by level)."""
    if detail == "short":
        return {f"{key}{index}": {
            "matched": 0,
            "semiMatched": 0,
            "mismatched": 0,
            "rating": "not trustworthy",
            "pm": model,
        }
        }
    elif detail == "moderate" or detail == "swagger":
        return {f"{key}{index}": {
            "matched": {"count": 0, "sources": []},
            "semiMatched": {"count": 0, "sources": []},
            "mismatched": {"count": 0, "sources": []},
            "rating": "not trustworthy",
            "pm": model,
        }
        }

    elif detail == "detailed" or detail == "in_depth":
        return {f"{key}{index}": {
        "matched": {
          "count": 0,
          "sources": [],
          "summary": "No matched values were provided for evaluation."
        },
        "semiMatched": {
          "count": 0,
          "sources": [],
          "summary": "No semiMatched values were provided for evaluation."
        },
        "mismatched": {
          "count": 0,
          "sources": [],
          "summary": "No mismatched values were provided for evaluation."
        },
        "rating": "not trustworthy",
        "justification": "Since no matched values were provided, the semantic comparison cannot establish trustworthiness.",
        "pm": model,
        }
        }
    else:
        return {f"{key}{index}": {
            "matched": {"count": 0, "sources": []},
            "semiMatched": {"count": 0, "sources": []},
            "mismatched": {"count": 0, "sources": []},
            "rating": "not trustworthy",
            "pm": model,
        }
        }


def format_trivial_results(detail, matched_obj, model):
    """
    Build default result templates for cases where no meaningful comparison is possible.

    Notes:
    - If the base value is a LIST, returns one entry per element (index 1..n).
    - Otherwise returns a single entry for the key.
    """
    if matched_obj.base_type == DataType.LIST:
        results = {}
        if matched_obj.base_entity.value:
            for i, obj in enumerate(matched_obj.base_entity.value):
                results.update(_format_output(detail, matched_obj.base_entity.key, i + 1, model))
        else:
            return _format_output(detail, matched_obj.base_entity.key, 1, model)
        return results
    else:
        return _format_output(detail, matched_obj.base_entity.key, 1, model)
