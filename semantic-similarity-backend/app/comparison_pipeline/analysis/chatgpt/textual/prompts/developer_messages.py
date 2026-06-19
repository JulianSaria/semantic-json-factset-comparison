"""
Developer-message generator (textual prompting mode).

This module builds the *developer message* used for textual runs ("prompt_par" and "prompt_single").
It reuses common prompt blocks from the functional developer-message module and adds the
textual-only *JSON output schema* section (since textual runs require the model to print JSON).

Prompt blocks are assembled to match the thesis structure:

- Introductory Statement
- Data Type Handling Instructions
- Semantic Matching Rules
- Output-Schema Definition
- Source-ID Extraction Rules
- Final Validation Rules

Entry points:
- `generate_developer_message_async(...)` for prompt_par (single-task per request)
- `generate_developer_message_sync(...)` for prompt_single (multi-task in one request)
"""

from app.comparison_pipeline.analysis.chatgpt.functional.prompts.developer_messages import categorize_simple_type,\
    categorize_set_type, compare_values_guideline, matched_is_list_rule, id_guideline, determine_base_name, introductory_statement


# ---------------------------------------------------------------------------
# Output-Schema Definition
# ---------------------------------------------------------------------------

SHORT_SCHEMA = (
    "### JSON Output Schema: \n\n"
    "{\n"
    ' "<base_key><index>": {\n'
    '       "matched": <number of matched value objects classified "matched">,\n'
    '       "semiMatched": <number of matched value objects classified "semiMatched">,\n'
    '       "mismatched": <number of matched value objects classified "mismatched">,\n'
    '       "rating": "<trustworthy|partially trustworthy|not trustworthy>"\n'
    "   }\n"
    "}\n\n"
)

MODERATE_SCHEMA = (
    "For keys matched, semiMatched and mismatched, include:\n"
    "  - A list of matched objects' source_ids\n"
    "### JSON Output Schema: \n\n"
    "{\n"
    ' "<base_key><index>": {\n'
    '      "matched": { "sources": [ ... ] },\n'
    '      "semiMatched": { "sources": [ ... ] },\n'
    '      "mismatched": { "sources": [ ... ] },\n'
    '      "rating": "<trustworthy|partially trustworthy|not trustworthy>"\n'
    "   }\n"
    "}\n\n"
)

SWAGGER_SCHEMA = (
    "For keys matched, semiMatched and mismatched, include:\n"
    "  - A list of matched objects' source_ids \n\n"
    "For matched include additionally: \n"
    "  - A list of zero-based indices aligned with `sources`. For each `sources[i]`,"
    " provide the index of the single list element that justified the `matched` classification. "
    "Use `-1` if the matched value is not a list or no element qualifies. \n"
    
    "### JSON Output Schema: \n\n"
    "{\n"
    ' "<base_key><index>": {\n'
    '      "matched": { "sources": [ ... ], indices: [ ... ] },\n'
    '      "semiMatched": { "sources": [ ... ] },\n'
    '      "mismatched": { "sources": [ ... ] },\n'
    '      "rating": "<trustworthy|partially trustworthy|not trustworthy>"\n'
    "   }\n"
    "}\n\n"
)

DETAILED_SCHEMA = (
    "For keys matched, semiMatched and mismatched, include:\n"
    "  - A list of matched objects' source_ids \n"
    "  - A summary (max 2 sentences) for that specific category (matched, semiMatched, or mismatched) "
    "that highlights prominent cases and interesting edge cases of that category. \n"
    "Also, the 'rating' of the value should be justified with at most 2 sentences.\n\n"
    "### JSON Output Schema: \n\n"
    "{\n"
    ' "<base_key><index>": {\n'
    '      "matched": {"sources": [ ... ], "summary": "<summary>" },\n'
    '      "semiMatched": {"sources": [ ... ], "summary": "<summary>" },\n'
    '      "mismatched": {"sources": [ ... ], "summary": "<summary>" },\n'
    '      "rating": "<trustworthy|partially trustworthy|not trustworthy>", \n'
    '      "justification": "<justification for the rating>"\n'
    "   }\n"
    "}\n\n"
)
IN_DEPTH_SCHEMA = (
    "For keys matched, semiMatched and mismatched, include:\n"
    "  - For every matched value, include an object with the source_id of the matched object and a one-sentence explanation for its categorization\n"
    "  - A summary (max 2 sentences) for that specific category (matched, semiMatched, or mismatched) "
    "that highlights prominent cases and interesting edge cases of that category. \n"
    "Also, the 'rating' of the value should be justified with at most 2 sentences.\n\n"
    "### JSON Output Schema: \n\n"
    "{\n"
    ' "<base_key><index>": {\n'
    '     "matched": { "sources": [ { "source": <source_id>, "explanation": "<explanation>" }, ... ], "summary": "<summary>" },\n'
    '     "semiMatched": { "sources": [ { "source": <source_id>, "explanation": "<explanation>" }, ... ], "summary": "<summary>" },\n'
    '     "mismatched": { "sources": [ { "source": <source_id>, "explanation": "<explanation>" }, ... ], "summary": "<summary>" },\n'
    '     "rating": "<trustworthy|partially trustworthy|not trustworthy>", \n'
    '     "justification": "<justification for the rating>"\n'
    "   }\n"
    "}\n\n"
)

SCHEMA_BY_DETAIL = {
    "short": SHORT_SCHEMA,
    "moderate": MODERATE_SCHEMA,
    "swagger": SWAGGER_SCHEMA,
    "detailed": DETAILED_SCHEMA,
    "in_depth": IN_DEPTH_SCHEMA,
}


def output_schema_section(detail: str) -> str:
    """
    Return the JSON output-schema instruction block for the given detail level.

    Textual prompting requires the model to print JSON. The schema is therefore embedded into the
    developer message (unlike functional/tool-calling mode, where the schema is enforced by tools).
    """
    return SCHEMA_BY_DETAIL.get((detail or "").lower(), SHORT_SCHEMA)


# ---------------------------------------------------------------------------
# Final Validation Rules (textual-specific variant)
# ---------------------------------------------------------------------------

def verification_of_values(detail: str, is_list: bool) -> str:
    """
    Add a final validation checklist (textual mode variant).

    For base lists, validation applies per generated element object. For non-list bases, validation
    applies once for the single produced object.
    """
    verification = "### Final Validation (Must Pass):\n"
    verification += "After generating the comparison result, perform an internal consistency check to ensure:\n"
    if detail != "short":
        if is_list:
            verification += (
                "Every matched value object’s source_id appears **exactly once** across the `matched`, `semiMatched` "
                "and `mismatched` group for **every element** of the JSON object."
            )
        else:
            verification += (
                "- The `matched`, `semiMatched`, and `mismatched` group contains every matched object source_id "
                "**exactly once**.\n"
            )
    else:
        if is_list:
            verification += (
                "The sum of every `matched`, `semiMatched`, and `mismatched` group for ** every element ** " 
                "of the JSON Object is exactly the total number of matched value objects. "
            )
        else:
            verification += (
                "The sum of the `matched`, `semiMatched`, and `mismatched` group is exactly the total " 
                "number of matched value objects."
            )
    return verification


# ---------------------------------------------------------------------------
# Assembly: developer message for textual prompting
# ---------------------------------------------------------------------------

def generate_developer_message(domain, detail, base_is_simple, base_is_list, base_is_dict, matched_is_list,
                               is_multiple_tasks):
    """
    Assemble the full developer message for textual prompting.

    Blocks (in order):
    - Introductory Statement
    - Data Type Handling Instructions (base-type rules + matched-list handling)
    - Semantic Matching Rules
    - Output-Schema Definition (detail-dependent)
    - Source-ID Extraction Rules (detail-dependent)
    - Output Format Constraints
    - Final Validation Rules
    """

    base_name = determine_base_name(base_is_simple, base_is_list, base_is_dict)
    parts: list[str] = []

    # Introductory Statement
    parts.append(introductory_statement(domain, base_name, is_multiple_tasks))

    # Data Type Handling Instructions (base-type specific)
    if base_is_simple:
        parts.append(
            "### Comparison Rules for Base Values: \n"
            "- Each matched value must be classified in relation to the **base value**. \n"
            "- The only allowed categories are: `matched`, `semiMatched` or `mismatched` \n"
            "- No matched value may be skipped: every matched value must appear in **exactly one** category.\n"
            "- Each matched value must be classified **exactly once**. It is not allowed to classify a "
            "matched value into multiple categories. \n"
        )
    if base_is_dict:
        parts.append(
            "### Comparison Rules for Base Dictionary Values: \n"
            "- Each matched value must be classified in relation to the **base dictionary value**. \n"
            "- The only allowed categories are: `matched`, `semiMatched` or `mismatched` \n"
            "- No matched value may be skipped: every matched value must appear in **exactly one** category.\n"
            "- Each matched value must be classified **exactly once**. It is not allowed to classify a "
            "matched value into multiple categories. \n"
        )

    if base_is_list:
        parts.append(
            "### Comparison Rules for Base List Values:\n"
            "- If the base value is a valid JSON array, generate one JSON object per array element. "
            "Each JSON object must follow the exact structure defined below, so "
            "create multiple JSONs with the same key name that are separated by newlines.\n"
            "- Each JSON object should reflect the classification of matched values for a single element of the base "
            "list value. \n "
            "- Each matched value must be classified as either `matched`, `semiMatched` "
            "or `mismatched` for every **base list element**. \n"
            "- Each matched value must be classified **exactly once** for every **base list element**. It is not "
            "allowed to classify a matched value into multiple categories for a **base list element**. \n"
        )

    # Data Type Handling Instructions (matched list handling)
    if not base_is_list and matched_is_list:
        parts.append(
            "### Comparison Rules for Matched List Values:\n"
            "- When the matched value is a list, do **not** assume positional alignment when comparing. "
            "The base value must be compared independently to all matched value elements. \n"
        )
    if matched_is_list and base_is_list:
        parts.append(
            "- When the matched value is a list, do **not** assume positional alignment when comparing. "
            "Each base value element must be compared independently to all matched values. \n"
            "- Matched values must be evaluated repeatedly for each base element — i.e., they are not consumed "
            "or excluded after being used in another comparison. \n"
        )

    parts.append(matched_is_list_rule(base_name[2], matched_is_list, detail))

    # Semantic Matching Rules
    parts.append(compare_values_guideline(base_name[2]))

    # Output-Schema Definition (detail-dependent; textual-only)
    sources = "Count" if detail == "short" else "Source_ids"
    parts.append(
        "### Structure of Each JSON Object:\n"
        "Each JSON object must include the following keys: \n"
        f"   - 'matched': {sources} of semantically equivalent matched values.\n"
        f"   - 'semiMatched': {sources} of largely similar matched values with minor differences.\n"
        f"   - 'mismatched': {sources} of semantically different or empty matched values.\n"
        f"   - 'rating': Overall trust assessment derived from the classifications of the matched values. \n \n"
        "### Key Naming Convention:\n"
        "Each JSON object must be wrapped with a key in the format `<base_key><index>`, where: \n"
        "   - `<base_key>` = original key name from the base JSON. \n"
        "   - `<index>` = sequential integer starting at 1. "
    )

    if base_is_list:
        parts.append(
            " For base list values, assign a unique, incrementing index for each element. \n \n"
        )
    else:
        parts.append("Do not output more than one JSON object. \n \n")

    parts.append(output_schema_section(detail))
    parts.append(
        "### Output Format:\n"
        "   - Each JSON output must be valid; if multiple, separate by newlines. \n"
        "   - Do not output any additional information or explanations except the JSON. \n \n"
    )

    # Source-ID Extraction Rules
    parts.append(id_guideline(detail))

    # Final Validation Rules
    parts.append(verification_of_values(detail, base_is_list))

    return "".join(parts)


# ---------------------------------------------------------------------------
# Entry points
# ---------------------------------------------------------------------------

def generate_developer_message_async(domain: str, base_type, matched_type, detail: str) -> str:
    """
    Generate the developer message for prompt_par (one task per request).

    - `base_type` is a single DataType (SIMPLE/LIST/DICT).
    - `matched_type` is a set of DataTypes observed among matched values.
    - `is_multiple_tasks=False` because each request contains exactly one task.
    """
    base_is_simple, base_is_list, base_is_dict = categorize_simple_type(base_type)
    _, matched_is_list, _ = categorize_set_type(matched_type)

    return generate_developer_message(
        domain=domain,
        detail=detail,
        base_is_simple=base_is_simple,
        base_is_list=base_is_list,
        base_is_dict=base_is_dict,
        matched_is_list=matched_is_list,
        is_multiple_tasks=False,
    )


def generate_developer_message_sync(domain: str, base_type, matched_type, detail: str) -> str:
    """
    Generate the developer message for prompt_single (multiple tasks in one request).

    - `base_type` is a *set* of DataTypes because prompt_single can mix tasks.
    - `matched_type` is a set of DataTypes observed among matched values across all tasks.
    - `is_multiple_tasks=True` because the user message contains multiple tasks separated by "-----".
    """
    base_is_simple, base_is_list, base_is_dict = categorize_set_type(base_type)
    _, matched_is_list, _ = categorize_set_type(matched_type)

    return generate_developer_message(
        domain=domain,
        detail=detail,
        base_is_simple=base_is_simple,
        base_is_list=base_is_list,
        base_is_dict=base_is_dict,
        matched_is_list=matched_is_list,
        is_multiple_tasks=True
    )
