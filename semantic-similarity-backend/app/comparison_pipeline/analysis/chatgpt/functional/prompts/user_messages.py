"""
User-message generator (functional mode).

This module builds the *user message* for function/tool-calling runs ("func"). It formats
the base key/value and wraps each matched value into a stable JSON block with an integer
`id` (1..N), `source`, and `value`. The `id` range is later used as a compact reference
inside the tool-call result and is converted back into hyperlinks via a lookup table.
The order of matched values is normalized with a lightweight heuristic:
1) sort by value type priority (so similar structures cluster and the model sees a stable shape),
2) then sort by a language proxy derived from the URL TLD (e.g., ".com" before ".de").
This mitigates ordering sensitivity where non-English first items can reduce classification quality
due to stronger English-language priors. The heuristic is best-effort and not perfect
(e.g., some ".com" pages are not English).


The main entry point is `generate_user_message_async(...)`, which builds the complete user message
for a single `MatchedKey` in function-calling mode. The function returns `(user_message, lookup_table)`,
 where `lookup_table` maps each numeric ID to the original source URL for later hyperlink rewriting.
"""

from app.model.MatchedKey import MatchedKey, DataType
from collections import OrderedDict
from urllib.parse import urlparse
from typing import Any, List, Dict, Tuple
import json

# ---------------------------------------------------------------------------
# Ordering Heuristics
# ---------------------------------------------------------------------------

# Type ordering is base-type dependent to stabilize prompt shape.
# Lower number => earlier in the prompt.
TYPE_PRIORITY_SIMPLE = OrderedDict([
    ('str', 0),
    ('int', 1),
    ('float', 1),
    ('dict', 2),
    ('list', 3)
])

TYPE_PRIORITY_LIST = OrderedDict([
    ('list', 0),
    ('dict', 1),
    ('str', 2),
    ('int', 3),
    ('float', 3),
])

TYPE_PRIORITY_DICT = OrderedDict([
    ('dict', 0),
    ('list', 1),
    ('str', 2),
    ('int', 3),
    ('float', 3),
])

# Language proxy ordering based on URL TLD (best-effort).
# Earlier entries are shown first; unknown TLDs are mapped to "other".
LANG_ORDER = ['com', 'de', 'fr', 'es', 'it', 'pt', 'other']


def get_language_from_url(url: str) -> str:
    """
    Return a coarse language proxy derived from the URL's TLD.

    This is a lightweight heuristic for ordering inputs; it does *not* guarantee the actual page language.
    Examples:
      - https://example.com/... -> "com"
      - https://example.de/...  -> "de"
      - malformed/unknown URL   -> "other"
    """
    try:
        domain = urlparse(url).netloc
        suffix = domain.split(".")[-1] if domain else ""
        return suffix if suffix in LANG_ORDER else "other"
    except Exception:
        return "other"


def combined_sort_key(entity: Any, type_priority: OrderedDict) -> Tuple[int, int]:
    """
    Compute the ordering key for a matched entity.

    Order:
    1) type priority (base-type dependent) to stabilize structure
    2) language proxy (TLD) to prefer English-leaning sources early (".com" first)

    Returns:
      (type_index, lang_index)
    """
    lang = get_language_from_url(getattr(entity, "source", ""))
    lang_index = LANG_ORDER.index(lang) if lang in LANG_ORDER else len(LANG_ORDER)

    type_name = type(getattr(entity, "value", None)).__name__.lower()
    type_index = type_priority.get(type_name, 99)

    return type_index, lang_index


# ---------------------------------------------------------------------------
# Base-Type Handling
# ---------------------------------------------------------------------------

def get_base_value_type_string(value_type: DataType) -> Tuple[str, OrderedDict]:
    """
    Return a display label for the base value type and the matching type-priority map.
    """
    if value_type == DataType.DICT:
        return "Base Dictionary Value", TYPE_PRIORITY_DICT
    if value_type == DataType.LIST:
        return "Base List Value", TYPE_PRIORITY_LIST
    if value_type == DataType.SIMPLE:
        return "Base Value", TYPE_PRIORITY_SIMPLE
    return "Base Value", TYPE_PRIORITY_SIMPLE


# ---------------------------------------------------------------------------
# Matched-Value Block Construction
# ---------------------------------------------------------------------------

def generate_matched_object_text(matched_entities, type_priority, base_value_type):
    """
    Build the matched-value section of the user message.

    Behavior:
    - If there are no matched entities, emit a short message and an empty lookup table.
    - Otherwise:
      - Sort matched entities by (type priority, language proxy) (Evaluation §5.2.4).
      - Convert each matched entity into a JSON block via `m.to_block(i)` with stable IDs 1..N.
      - Return:
        - A textual prompt containing the JSON blocks
        - A lookup table mapping `id -> source URL` for later link rewriting

    Returns:
      (matched_section: str, lookup_table: dict[int, str])
    """
    if not matched_entities:
        msg = (
            "Compare the base value with the following matched values (which may be of different types):\n"
            "There are no matched values to compare.\n"
        )
        return msg, {}

    # Ordering heuristic
    ordered = sorted(matched_entities, key=lambda e: combined_sort_key(e, type_priority))

    blocks: List[Dict[str, Any]] = []
    lookup_table: Dict[int, str] = {}

    for i, m in enumerate(ordered, start=1):
        # Expected: to_block(i) => {"id": i, "source": "...", "value": ...}
        blocks.append(m.to_block(i))
        lookup_table[i] = m.source

    sections = [json.dumps(block, ensure_ascii=False, indent=2) for block in blocks]

    matched_section = (
            "Each matched value is wrapped in an object with `id`, `source`, and `value`. "
            f"Compare the {base_value_type} with the `value` field of the following {len(ordered)} matched values "
            "(which may be of different types):\n"
            + "\n".join(sections)
            + "\n\n"
    )

    return matched_section, lookup_table


# ---------------------------------------------------------------------------
# Entry Point
# ---------------------------------------------------------------------------

def generate_user_message_async(matched_obj: MatchedKey, detail):
    """
    Generate the user message for a single MatchedKey in function-calling mode.

    Sections:
    - Base Context Header: domain cue + base key/value
    - Matched-Value Blocks: stable JSON blocks with ordering heuristic
    - Consistency Constraints: forces coverage across all matched IDs in tool-call output

    Returns:
     (user_message: str, lookup_table: dict[int, str])
    """
    base_value_type, type_priority = get_base_value_type_string(matched_obj.base_type)

    # Base Context Header
    user_message = (
        f"Evaluate the semantic meaning within the context of the domain '{matched_obj.base_entity.key}' "
        "for the following:\n"
        f"Base Key: {matched_obj.base_entity.key}, {base_value_type}: {matched_obj.base_entity.value}\n"
    )

    # Matched-Value Blocks (+ lookup table for later link rewriting)
    matched_section, lookup_table = generate_matched_object_text(
        matched_obj.matched_entities,
        type_priority,
        base_value_type,
    )
    user_message += matched_section
    n = len(matched_obj.matched_entities)
    user_message += f"The number of matched values to evaluate is {n}.\n"

    # Consistency Constraints (count / coverage checks)
    # These constraints are phrased against the function arguments (`get_comparison`) because outputs are tool calls.
    if (detail or "").lower() != "short":
        if matched_obj.base_type is DataType.LIST:
            user_message += "Ensure for every `elementName` in the args of the `get_comparison` function that:\n"
        else:
            user_message += "Ensure in the args of the `get_comparison` function that:\n"

        user_message += (
            f"- len(matched.sources) + len(semiMatched.sources) + len(mismatched.sources) == {n}.\n"
            f"- Each source_id in the range 1 - {n} appears **exactly once** across the three groups "
            "(`matched`, `semiMatched`, `mismatched`), with no duplicates and no omissions.\n"
        )
    else:
        if matched_obj.base_type is DataType.LIST:
            user_message += (
                f"Ensure that: matched + semiMatched + mismatched == {n} for every `elementName` in the args of "
                "the `get_comparison` function."
            )
        else:
            user_message += (
                f"Ensure that: matched + semiMatched + mismatched == {n} in the args of the `get_comparison` function."
            )

    return user_message, lookup_table
