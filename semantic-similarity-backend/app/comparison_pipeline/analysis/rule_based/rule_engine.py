"""
Rule-based analysis engine for simple string-valued keys.

This module classifies base vs matched string values using Levenshtein similarity and
emits an analysis payload in the same schema as the LLM-based analysis (varies by `detail`).
Intended to be used when `rule_based_applicable(...)` returns True.
"""
from app.utils.create_anchor import create_anchor


def _is_simple_string(s: str) -> bool:
    """Returns True if s is a string whose length is <= 50 characters and has fewer than 3 words."""
    if not isinstance(s, str):
        return False
    if any(c.isdigit() for c in s):
        return False
    if len(s) > 50:
        return False
    if len(s.split()) >= 3:
        return False
    return True


def _levenshtein_distance(s1: str, s2: str) -> int:
    """Compute the Levenshtein distance between two strings."""
    if len(s1) < len(s2):
        return _levenshtein_distance(s2, s1)
    if len(s2) == 0:
        return len(s1)
    previous_row = list(range(len(s2) + 1))
    for i, c1 in enumerate(s1):
        current_row = [i + 1]
        for j, c2 in enumerate(s2):
            insertions = previous_row[j + 1] + 1
            deletions = current_row[j] + 1
            substitutions = previous_row[j] + (c1 != c2)
            current_row.append(min(insertions, deletions, substitutions))
        previous_row = current_row
    return previous_row[-1]


def _construct_rule_response_for_entity(base_entity, comparisons, detail: str) -> dict:
    """
    Aggregate per-source comparison results into an analysis payload for one base key.

    Builds the analysis object keyed as "<base_key>1" and formats the output schema according
    to `detail` (short/moderate/swagger/detailed/in_depth). The overall rating is derived from
    the presence of mismatched/semiMatched counts.
    """
    counts = {"matched": 0, "semiMatched": 0, "mismatched": 0}
    sources = {"matched": set(), "semiMatched": set(), "mismatched": set()}

    for comp in comparisons:
        mt = comp["match_type"]
        counts[mt] += 1
        sources[mt].add(comp["source"])

    # Determine overall rating based on counts.
    if counts["mismatched"] == 0:
        if counts["semiMatched"] == 0:
            rating = "trustworthy"
        else:
            rating = "partially trustworthy"
    else:
        rating = "not trustworthy"

    key_with_index = base_entity.key + "1"
    if detail == "short":
        response = {
            key_with_index: {
                "matched": counts["matched"],
                "semiMatched": counts["semiMatched"],
                "mismatched": counts["mismatched"],
                "rating": rating
            }
        }
    elif detail == "moderate":
        response = {
            key_with_index: {
                "matched": {"count": counts["matched"], "sources": list(sources["matched"])},
                "semiMatched": {"count": counts["semiMatched"], "sources": list(sources["semiMatched"])},
                "mismatched": {"count": counts["mismatched"], "sources": list(sources["mismatched"])},
                "rating": rating,
                "pm": "rule-based"
            }
        }
    elif detail == "swagger":
        response = {
            key_with_index: {
                "matched": {"count": counts["matched"], "sources": list(sources["matched"]), "indices": [-1] * len(sources["matched"])},
                "semiMatched": {"count": counts["semiMatched"], "sources": list(sources["semiMatched"])},
                "mismatched": {"count": counts["mismatched"], "sources": list(sources["mismatched"])},
                "rating": rating,
                "pm": "rule-based"
            }
        }
    elif detail == "detailed":
        response = {
            key_with_index: {
                "matched": {"count": counts["matched"], "sources": list(sources["matched"]),
                            "summary": "All perfect matches observed." if counts["matched"] > 0 else ""},
                "semiMatched": {"count": counts["semiMatched"], "sources": list(sources["semiMatched"]),
                                "summary": "Minor differences detected." if counts["semiMatched"] > 0 else ""},
                "mismatched": {"count": counts["mismatched"], "sources": list(sources["mismatched"]),
                               "summary": "Significant differences observed." if counts["mismatched"] > 0 else ""},
                "rating": rating,
                "pm": "rule-based"
            }
        }
    elif detail == "in_depth":
        response = {
            key_with_index: {
                "matched": {"count": counts["matched"],
                            "sources": [{"source": src, "explanation": "Identical value."} for src in
                                        list(sources["matched"])],
                            "summary": "Perfect match for all sources." if counts["matched"] > 0 else ""},
                "semiMatched": {"count": counts["semiMatched"],
                                "sources": [{"source": src, "explanation": "One character difference."} for src in
                                            list(sources["semiMatched"])],
                                "summary": "Minor variations are present." if counts["semiMatched"] > 0 else ""},
                "mismatched": {"count": counts["mismatched"],
                               "sources": [{"source": src, "explanation": "Significant difference."} for src in
                                           list(sources["mismatched"])],
                               "summary": "Notable mismatches observed." if counts["mismatched"] > 0 else ""},
                "rating": rating,
                "pm": "rule-based"
            }
        }
    else:
        # Default to the short format.
        response = {
            key_with_index: {
                "matched": counts["matched"],
                "semiMatched": counts["semiMatched"],
                "mismatched": counts["mismatched"],
                "rating": rating
            }
        }
    return response


def rule_based_applicable(matched_obj) -> bool:
    """Return True if base + all matched values are short, digit-free strings (safe for Levenshtein rule analysis)."""
    base_val = matched_obj.base_entity.value
    if not _is_simple_string(base_val):
        return False
    for match in matched_obj.matched_entities:
        # Also check that the matched values are strings and simple.
        if not isinstance(match.value, str) or not _is_simple_string(match.value):
            return False
    return True


def rule_based_response(matched_obj, detail: str) -> dict:
    """
    Produce rule-based analysis for one MatchedKey.

    Compares base string against each matched string using Levenshtein similarity and classifies
    each as matched / semiMatched / mismatched. The result is keyed by "<base_key>1" and follows
    the response schema dictated by `detail`.
    """
    base_entity = matched_obj.base_entity
    base_value = base_entity.value
    comparisons = []
    for match in matched_obj.matched_entities:
        dist = _levenshtein_distance(base_value, match.value)
        max_len = max(len(base_value), len(match.value))
        similarity = 1 - dist / max_len if max_len > 0 else 0
        if similarity >= 0.99:
            match_type = "matched"
            explanation = "Identical value."
        elif similarity >= 0.8:
            match_type = "semiMatched"
            explanation = "One character difference."
        else:
            match_type = "mismatched"
            explanation = "Significant difference."
        # Format the source as an HTML hyperlink.
        source_link = create_anchor(match.source)
        comparisons.append({
            "match_type": match_type,
            "source": source_link,
            "explanation": explanation
        })
    return _construct_rule_response_for_entity(base_entity, comparisons, detail)


def rule_based_response_collection(matched_obj_dict: dict, detail: str) -> dict:
    """Run `rule_based_response` for multiple MatchedKey objects and merge the resulting analysis maps."""
    responses = {}
    for base_entity, matched_obj in matched_obj_dict.items():
        resp = rule_based_response(matched_obj, detail)
        responses.update(resp)
    return responses