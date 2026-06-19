"""
Utilities to parse LLM-produced "analysis" output that should be JSON but may contain minor formatting errors.

The parser:
- extracts top-level JSON objects from free text,
- attempts json.loads on each object,
- applies heuristic repairs keyed by expected key names if parsing fails or keys are missing.
"""
import json
import re
from flask import current_app


def _repair_between_keys(head, tail, replacement, text, forbidden=None):
    """Heuristically fix malformed separators/closures in `text` between JSON keys `head` and `tail`."""
    def fix_match(m):
        snippet = m.group(0)

        # Separate trailing whitespace
        stripped = snippet.rstrip()
        remove = ""
        for char in replacement:
            remove += f"\\{char}"

        # Remove any partial chars at the end that are already in wrong order
        snippet = re.sub(rf'[\s{remove}]+$', '', stripped) + replacement
        return snippet

    if forbidden:
        forbidden_esc = re.escape(forbidden)
        pattern = (
            rf'("{head}"\s*:'
            rf'(?:'
            rf'(?!{forbidden_esc})'  # at each position, "forbidden" must not start
            rf'[\s\S]'               # consume one char
            rf')*?)'
            rf'(?="{tail}")'
        )
    else:
        pattern = rf'("{head}"\s*:\s*.*?)(?="{tail}")'

    return re.sub(pattern, fix_match, text, flags=re.DOTALL)


def _repair_all(text, keynames):
    """
    Apply a sequence of heuristic repairs to malformed analysis JSON text.

    The repairs are keyed by expected `keynames` and attempt to fix missing/incorrect
    separators and braces between known fields across detail levels.
    """
    for i, key_name in enumerate(keynames):
        if i == 0:
            first_entry = text.find(f'"{key_name}"')
            text = text[first_entry:]
            text = "{\n" + text
        text = _repair_between_keys(key_name, "matched", "{\n", text)
        text = _repair_between_keys("justification", key_name, "\n}\n}\n{\n", text)
        text = _repair_between_keys("rating", key_name, "\n}\n}\n{\n", text, "justification")

    text = _repair_between_keys("matched", "semiMatched", ",\n", text, "sources")
    text = _repair_between_keys("semiMatched", "mismatched", ",\n", text, "sources")
    text = _repair_between_keys("mismatched", "rating", ",\n", text, "sources")
    text = _repair_between_keys("matched", "sources", "{\n", text)
    text = _repair_between_keys("semiMatched", "sources", "{\n", text)
    text = _repair_between_keys("mismatched", "sources", "{\n", text)
    text = _repair_between_keys("sources", "semiMatched", "]},\n", text, "summary")
    text = _repair_between_keys("sources", "mismatched", "]},\n", text, "summary")
    text = _repair_between_keys("sources", "rating", "]},\n", text, "summary")
    text = _repair_between_keys("sources", "summary", "],\n", text, "source")
    text = _repair_between_keys("sources", "source", "[\n{\n", text)
    text = _repair_between_keys("source", "explanation", ",\n", text)
    text = _repair_between_keys("explanation", "source", "\n},\n{\n", text, "summary")
    text = _repair_between_keys("explanation", "summary", "}\n],\n", text)
    text = _repair_between_keys("summary", "semiMatched", "\n},\n", text)
    text = _repair_between_keys("summary", "mismatched", "\n},\n", text)
    text = _repair_between_keys("summary", "rating", "\n},\n", text)
    text = _repair_between_keys("rating", "justification", ",\n", text)

    closing_quote = text.rfind('"')
    text = text[:closing_quote + 1] + "\n}\n}"
    return text


def _extract_json_objects(text: str):
    """Extract top-level JSON object substrings from `text` using brace-depth counting (string/escape-aware)."""
    objs = []
    buf = []
    depth = 0
    in_str = False
    esc = False

    for ch in text:
        if depth == 0:
            # wait for the start of a JSON object
            if ch == '{':
                buf = ['{']
                depth = 1
                in_str = False
                esc = False
            else:
                continue
        else:
            buf.append(ch)
            if in_str:
                if esc:
                    esc = False
                elif ch == '\\':
                    esc = True
                elif ch == '"':
                    in_str = False
            else:
                if ch == '"':
                    in_str = True
                elif ch == '{':
                    depth += 1
                elif ch == '}':
                    depth -= 1
                    if depth == 0:
                        # complete object
                        chunk = ''.join(buf)
                        objs.append(chunk)
                        buf = []
    return objs


def parse_analysis_response(text: str, keynames):
    """
    Parse analysis text containing one or more JSON objects and merge them into a single dict.

    Behavior:
    - Extracts all top-level JSON objects from `text` and tries to json-decode them.
    - If decoding fails, or if expected keys are missing, applies heuristic repairs based on `keynames`
    and retries parsing.

    Parameters:
    text (str): Raw model output (may include extra text; may contain multiple JSON objects).
    keynames (list[str] | list[list[str]]): Expected top-level keys. Nested lists are flattened.

    Returns:
    dict: Merged mapping of all parsed JSON objects (later objects overwrite earlier keys on conflicts).
    """
    def repair_json(text, flat_keynames):
        new_map = {}
        text = _repair_all(text, flat_keynames)
        try:
            json_chunks_repaired = _extract_json_objects(text)
            for chunk_repaired in json_chunks_repaired:
                obj = json.loads(chunk_repaired)
                new_map.update(obj)
            return new_map
        except json.JSONDecodeError as e:
            current_app.logger.warning("Unrecoverable JSON error even after repairing:", repr(chunk_repaired), e)

    flat_keynames = [sub for item in keynames for sub in (item if isinstance(item, list) else [item])]
    json_chunks = _extract_json_objects(text)
    analysis_map = {}

    for chunk in json_chunks:
        try:
            obj = json.loads(chunk)
            analysis_map.update(obj)

        except json.JSONDecodeError as e:
            current_app.logger.warning("Had to repair JSON because of: ", e)
            analysis_map = repair_json(text, flat_keynames)

    if not analysis_map:
        current_app.logger.warning("Tried to repair JSON because the map is empty.")
        analysis_map = repair_json(text, flat_keynames)

    missing_keys = []
    for key in flat_keynames:
        if key not in analysis_map:
            missing_keys.append(key)
    if missing_keys:
        current_app.logger.warning("Tried to repair JSON because following keys were missing in the mapping", missing_keys)
        analysis_map = repair_json(text, flat_keynames)

    return analysis_map


def text_to_map(result, keynames, API_endpoint):
    """
     Extract the assistant message text from an OpenAI SDK result and parse it into an analysis map.

     Parameters:
     result: OpenAI SDK result object (Responses or Completions shape).
     keynames: Expected analysis keys passed to `parse_analysis_response`.
     API_endpoint (str): "responses" or "completions" (controls where the text is extracted).

     Returns:
     dict: Parsed analysis mapping.
     """
    if API_endpoint == "completions":
        analysis_text = result.choices[0].message.content.strip()
    elif API_endpoint == "responses":
        msg = next(o for o in result.output if o.type == "message")
        analysis_text = next(c.text for c in msg.content if hasattr(c, "text")).strip()
    else:
        msg = next(o for o in result.output if o.type == "message")
        analysis_text = next(c.text for c in msg.content if hasattr(c, "text")).strip()

    analysis_map = parse_analysis_response(analysis_text, keynames)
    return analysis_map
