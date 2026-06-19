"""
Developer-message generator (functional mode).

This module builds the *developer message* used for function/tool-calling runs ("func").
The message is assembled from reusable prompt blocks, grouped to match the thesis structure:

- Introductory Statement
- Data Type Handling Instructions
- Semantic Matching Rules
- Source-ID Extraction Rules
- Final Validation Rules
- (The output schema itself is defined in `functions.py` as a function/tool schema, not as text.)

The main entry point is `generate_developer_message_async(...)`, which selects the correct
base-type instruction set (SIMPLE/LIST/DICT) and assembles the final developer message.
"""

from app.model.MatchedKey import DataType


# ---------------------------------------------------------------------------
# Data Type Handling (helpers)
# ---------------------------------------------------------------------------

def categorize_simple_type(value_type: DataType) -> tuple[bool, bool, bool]:
    """
    Categorize a single DataType enum value.

    Returns:
        (is_simple, is_list, is_dict)
    """
    return (
        value_type == DataType.SIMPLE,
        value_type == DataType.LIST,
        value_type == DataType.DICT,
    )


def categorize_set_type(value_type_set: set[DataType]) -> tuple[bool, bool, bool]:
    """
    Categorize a set of DataType values.

    Returns:
        (is_simple, is_list, is_dict)
    """
    return (
        DataType.SIMPLE in value_type_set,
        DataType.LIST in value_type_set,
        DataType.DICT in value_type_set,
    )


def determine_base_name(base_is_simple: bool, base_is_list: bool, base_is_dict: bool) -> list[str]:
    """
    Return base-value naming strings used inside prompt templates.

    The result contains three variants:
      - base_name[0]: singular emphasis used in single-task intro (e.g., "**base value**")
      - base_name[1]: plural emphasis used in multi-task intro
      - base_name[2]: plain label used inside rule text (e.g., "base value", "base list element", ...)

    This is purely prompt-text convenience.
    """
    if base_is_simple and base_is_list and base_is_dict:
        return [
            "",
            "**base values**, **base list values** or **base dictionary values** (depending on their data type)",
            "base value, base list element or base dictionary value",
        ]
    if base_is_simple and base_is_list:
        return [
            "",
            "**base values** or **base list values** (depending on their data type)",
            "base value or base list element",
        ]
    if base_is_simple and base_is_dict:
        return [
            "",
            "**base values** or **base dictionary values** (depending on their data type)",
            "base value or base dictionary value",
        ]
    if base_is_list and base_is_dict:
        return [
            "",
            "**base list values** or **base dictionary values** (depending on their data type)",
            "base list element or base dictionary value",
        ]
    if base_is_list:
        return ["**base list value**", "**base list values**", "base list element"]
    if base_is_dict:
        return ["**base dictionary value**", "**base dictionary values**", "base dictionary value"]
    return ["**base value**", "**base values**", "base value"]


# ---------------------------------------------------------------------------
# Introductory Statement
# ---------------------------------------------------------------------------

def introductory_statement(domain: str, base_name: list[str], multiple: bool) -> str:
    """
    Build the prompt intro section.

    Args:
        domain: Domain label for the expert role (e.g., "movie", "book").
        base_name: Output of `determine_base_name(...)`.
        multiple: Whether the user message contains multiple tasks separated by "-----".
    """
    if multiple:
        return (
            f"You are a {domain} expert specialized in semantic comparisons of JSON files. "
            "Each key-value pair from the *base JSON* has been pre-matched to its corresponding values "
            "from several *secondary JSONs*. "
            f"The values from the *base JSON* are referred to as {base_name[1]}, whereas the values from the "
            f"*secondary JSONs* are referred to as **matched values**. "
            "The user input will include multiple tasks that are separated by a '-----' line. "
            "For each task, follow these instructions:\n\n"
        )
    return (
        f"You are a {domain} expert specialized in semantic comparisons of JSON files. "
        "You receive one key–value pair from the *base JSON* and its corresponding values from several "
        "*secondary JSONs*. "
        f"The value from the *base JSON* is referred to as the {base_name[0]}, whereas the values from the "
        f"*secondary JSONs* are referred to as **matched values**. "
        "Follow these instructions:\n\n"
    )


# ---------------------------------------------------------------------------
# Data Type Handling Instructions (list-specific rule fragment)
# ---------------------------------------------------------------------------

def matched_is_list_rule(base_name: str, matched_is_list: bool, detail: str) -> str:
    """
    Add rules for cases where the matched value is a list.

    For `detail == "swagger"`, this additionally specifies how to populate `matched.indices`.
    """
    if matched_is_list:
        rule = (
            "- For any matched value that is also a list, a single item within it may justify a `matched` "
            f"classification if it preserves the core meaning of the **{base_name}**. "
            "Extra list items must be ignored and must **not** reduce the match quality or cause a "
            "`mismatched` classification.\n"
        )
        if detail == "swagger":
            rule += (
                "- When a list justifies `matched`, record the zero-based index of the single element that "
                "justified the match in `matched.indices` (aligned by position with `matched.sources`). "
                "If multiple elements qualify, pick the best single element and record its index. "
                "If the matched value is not a list/array or no element qualifies, record -1.\n"
                "- The `matched.indices` array must be the same length and order as `matched.sources`. "
                "Each `indices[i]` corresponds to `sources[i]`.\n"
            )
        return rule

    if detail == "swagger":
        return "- Fill the index field `-1` for every matched source, since there are no matched lists.\n"

    return ""


# ---------------------------------------------------------------------------
# Semantic Matching Rules
# ---------------------------------------------------------------------------

def compare_values_guideline(base_name: str = "base value") -> str:
    """
    Core semantic matching rules.

    This block defines the meaning of matched / semiMatched / mismatched relative to the base value.
    """
    return (
        "### Semantic Matching Rules (Apply Strictly)\n"
        f"You must **always** align to the {base_name}, even if most other sources use a different surface form. "
        f"The {base_name} is the single source of truth. Do **not** infer the canonical value from the majority "
        "of sources.\n"
        "A `matched value` is considered:\n"
        "**`matched`** if:\n"
        f"- It fully preserves the **core semantic meaning** of the {base_name}, regardless of differences in:\n"
        "    - Language (e.g., direct translations between **any** language)\n"
        "    - Data structure or representation (e.g., list vs string vs dict)\n"
        "    - Encoding, units or format style\n\n"
        "**`semiMatched`** if:\n"
        f"- It partially preserves the meaning of the {base_name}, but shows **minor surface-level or structural "
        "differences** such as:\n"
        "   - Capitalization, punctuation, or misspellings\n"
        "   - Slight deviations in detail (e.g., slightly different durations, partial omissions, small numerical "
        "differences)\n"
        "   - Ambiguous or paraphrased expressions that capture only part of the base meaning\n\n"
        "**`mismatched`** if:\n"
        f"- It differs clearly from the {base_name} in **meaning, intent, or factual detail**, so it no longer "
        "represents the same core concept, such as:\n"
        "   - Contradictory content or missing critical details\n"
        "   - An **empty** or null value\n\n"
    )


# ---------------------------------------------------------------------------
# Source-ID Extraction Rules
# ---------------------------------------------------------------------------

def id_guideline(detail: str) -> str:
    """
    Instruct the model to emit a source_id for each classified matched value, unless `detail == "short"`.
    """
    if detail == "short":
        return ""
    return (
        "### Source_ID Extracting Rules:\n"
        "- You must extract **exactly one** source_id per matched value object, which is the value of the `source_id` "
        "key.\n"
        "- Every `matched`, `semiMatched`, and `mismatched` group in the output contains every matched value object's "
        "source_id **exactly once**, which means that it was classified.\n"
    )


# ---------------------------------------------------------------------------
# Final Validation Rules
# ---------------------------------------------------------------------------

def verification_of_values(detail: str, is_list: bool) -> str:
    """
    Add a final validation checklist to reduce missing/duplicated classifications.

    For `detail != "short"`, this focuses on coverage of source_ids.
    For `detail == "short"`, this focuses on count consistency.
    """
    verification = "### Final Validation (Must Pass):\n"
    verification += "After generating the comparison result, perform an internal consistency check to ensure:\n"
    if detail != "short":
        if is_list:
            verification += (
                "- Every matched value object’s source_id appears **exactly once** across `matched`, `semiMatched` "
                "and `mismatched` for the corresponding `elementName`."
            )
        else:
            verification += (
                "- The `matched`, `semiMatched`, and `mismatched` groups contain every matched object source_id "
                "**exactly once**.\n"
            )
    else:
        if is_list:
            verification += (
                "- The sum of `matched`, `semiMatched`, and `mismatched` counts for the corresponding `elementName` "
                "equals the total number of matched value objects."
            )
        else:
            verification += (
                "- The sum of the `matched`, `semiMatched`, and `mismatched` counts equals the total number of matched "
                "value objects.\n"
            )
    return verification


# ---------------------------------------------------------------------------
# Assembly: per-base-type instruction sets
# ---------------------------------------------------------------------------

def instruction_simple_value_base(domain: str, detail: str, matched_is_list: bool) -> str:
    """
    Developer instructions for SIMPLE base values.
    """
    base_name = determine_base_name(True, False, False)
    return (
        f"{introductory_statement(domain, base_name, False)} "
        "### Comparison Rules for Base Values:\n"
        "- Each matched value must be classified in relation to the **base value**.\n"
        "- The only allowed categories are: `matched`, `semiMatched` or `mismatched`\n"
        "- No matched value may be skipped: every matched value must appear in **exactly one** category.\n"
        "- Each matched value must be classified **exactly once**. It is not allowed to classify a "
        "matched value into multiple categories.\n"
        f"{matched_is_list_rule(base_name[2], matched_is_list, detail)}\n"
        f"{compare_values_guideline(base_name[2])}"
        f"{id_guideline(detail)}"
        f"{verification_of_values(detail, False)}"
    )


def instruction_list_base(domain: str, detail: str, matched_is_list: bool) -> str:
    """
    Developer instructions for LIST base values.
    """
    base_name = determine_base_name(False, True, False)
    return (
        f"{introductory_statement(domain, base_name, False)} "
        "Note that as the base value is a list the `comparisons` array of the `get_comparison` function contains one "
        "object per element, in list order.\n"
        "### Comparison Rules for Base List Values:\n"
        "- Each base list element must be evaluated **independently**.\n"
        "- Each matched value must be re-evaluated **against each list element**.\n"
        "- Matched values are **not consumed** after being counted; they are reused across base elements.\n"
        "- Each matched value must be classified as either `matched`, `semiMatched` or `mismatched` relative to the "
        "current **base list element** (`elementName`).\n"
        "- Each matched value must be classified **exactly once** for every **base list element**.\n"
        "- If the base list is **empty**, create exactly one comparison object with elementName = '(no base elements)'\n"
        f"{matched_is_list_rule(base_name[2], matched_is_list, detail)}\n"
        f"{compare_values_guideline(base_name[2])}"
        f"{id_guideline(detail)}"
        f"{verification_of_values(detail, True)}"
    )


def instruction_dictionary_base(domain: str, detail: str, matched_is_list: bool) -> str:
    """
    Developer instructions for DICT base values.
    """
    base_name = determine_base_name(False, False, True)
    return (
        f"{introductory_statement(domain, base_name, False)} "
        "### Comparison Rules for Base Dictionary Values:\n"
        "- Each matched value must be classified in relation to the **base dictionary value**.\n"
        "- The only allowed categories are: `matched`, `semiMatched` or `mismatched`\n"
        "- No matched value may be skipped: every matched value must appear in **exactly one** category.\n"
        "- Each matched value must be classified **exactly once**.\n"
        f"{matched_is_list_rule(base_name[2], matched_is_list, detail)}\n"
        f"{compare_values_guideline(base_name[2])}"
        f"{id_guideline(detail)}"
        f"{verification_of_values(detail, False)}"
    )


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def generate_developer_message_async(domain: str, base_type: DataType, matched_type: set[DataType], detail: str) -> str:
    """
    Generate the developer message for one MatchedKey in functional/tool-calling mode.

    Selection logic:
    - chooses SIMPLE/LIST/DICT base instructions based on `base_type`
    - adapts list-specific guidance based on whether any matched values are lists (`matched_type`)
    - adapts source-id + indices guidance based on `detail`

    Args:
        domain: Domain label (e.g., "movie", "book").
        base_type: DataType of the base value.
        matched_type: Set of DataTypes observed among matched values.
        detail: Output detail level (short/moderate/detailed/in_depth/swagger).

    Returns:
        Developer message string.
    """
    _, matched_is_list, _ = categorize_set_type(matched_type)

    if base_type is DataType.SIMPLE:
        return instruction_simple_value_base(domain, detail, matched_is_list)
    if base_type is DataType.LIST:
        return instruction_list_base(domain, detail, matched_is_list)
    if base_type is DataType.DICT:
        return instruction_dictionary_base(domain, detail, matched_is_list)

    # fallback: treat unknown as SIMPLE semantics
    return instruction_simple_value_base(domain, detail, matched_is_list)