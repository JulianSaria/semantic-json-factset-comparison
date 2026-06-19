"""
User-message generator (textual prompting).

This module builds the *user message* for textual runs ("prompt_par" and "prompt_single"). It formats
the base key/value and emits the matched values as stable JSON blocks with an integer `id` (1..N),
`source`, and `value`. The `id` range is later used as a compact reference in the model output and
is converted back into hyperlinks via the lookup table returned by the generator.

The module intentionally reuses `generate_matched_object_text(...)` from the functional prompt package
so that matched-value block formatting and ordering remain consistent across run modes (type-priority
clustering + URL-TLD language proxy, e.g., ".com" before ".de"). This mitigates ordering sensitivity
where non-English first items can reduce classification quality due to stronger English-language priors.
The heuristic is best-effort and not perfect (e.g., some ".com" pages are not English).

For `prompt_single`, multiple tasks can be concatenated into a single user message by prefixing each
task with "### Task {i}" and separating tasks with "-----". A final guard instruction can be appended
to force the model to complete *all* tasks in one response without stopping.

The main entry point is `generate_user_message(...)`, which builds the complete user message for a
single `MatchedKey` in textual prompting mode. The function returns `(user_message, lookup_table)`,
where `lookup_table` maps each numeric ID to the original source URL for later hyperlink rewriting.
"""

from app.comparison_pipeline.analysis.chatgpt.functional.prompts.user_messages import generate_matched_object_text, get_base_value_type_string
from app.model.MatchedKey import DataType


def generate_user_message(matched_obj, detail, index: int = 1, task: bool = False):
    """
    Build the user message for one MatchedKey in textual prompting modes.

    Sections:
    - Base Context Header: domain cue + base key/value
    - Matched-Value Blocks: stable JSON blocks with ordering heuristic
    - Consistency Constraints: forces coverage across all matched IDs in tool-call output

    Returns:
    (user_message: str, lookup_table: dict[int, str])
    """
    # Base Context Header
    user_message = ""
    if task:
        user_message += f"### Task {index}: \n"

    base_value_type, type_priority = get_base_value_type_string(matched_obj.base_type)
    user_message += (
        f"Evaluate the semantic meaning within the context of the domain '{matched_obj.base_entity.key}' "
        f"for the following:\n"
    )
    user_message += (
        f"Base Key: {matched_obj.base_entity.key}, {base_value_type}: {matched_obj.base_entity.value}\n"
    )

    # Matched-Value Blocks (+ lookup table for later link rewriting)
    prompt, lookup_table = generate_matched_object_text(matched_obj.matched_entities, type_priority, base_value_type)
    user_message += prompt

    # Consistency Constraints (count / coverage checks)
    # These constraints are phrased against the JSON Objects.
    n = len(matched_obj.matched_entities)
    user_message += f"The number of matched values to evaluate is {n}. \n"

    # Only meaningful for base lists; for SIMPLE/DICT this will not be used.
    list_length = len(matched_obj.base_entity.value) if matched_obj.base_type is DataType.LIST else None

    if detail != "short":
        if matched_obj.base_type is DataType.LIST:
            user_message += f"Output {list_length} JSON Objects for **every element** of the base list value and ensure " \
                            f"for each JSON Object that: \n "
        else:
            user_message += f"Ensure for the JSON Object that: \n"
        user_message += f"- len(matched.sources) + len(semiMatched.sources) + len(mismatched.sources) == {n}. \n" \
                        f"- Each source_id in the range 1 - {n} appears **exactly once** across the three groups (" \
                        f"`matched`, `semiMatched`, `mismatched`), with no duplicates and no omissions. \n"
    else:
        if matched_obj.base_type is DataType.LIST:
            user_message += f"Output {list_length} JSON Objects for **every element** of the base list value and ensure " \
                            f"that: matched + semiMatched + mismatched == {n} for each JSON Object."
        else:
            user_message += f"Ensure that: matched + semiMatched + mismatched == {n} for " \
                            f"for the JSON Object. "
    user_message += "\n"
    return user_message, lookup_table


def add_complete_all_tasks_instruction(user_message, matched_keys_obj, reduce) -> str:
    """
    Append a hard constraint that forces the model to fully output all tasks in a single response.
    """
    return user_message + (
        f"Evaluate all {len(matched_keys_obj) - reduce} tasks completely in this message. Do not stop or ask for " \
        f"confirmation. Output every JSON object for each task, even if the output is long."
    )
