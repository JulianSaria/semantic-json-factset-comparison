import json
from openai.types.responses import ResponseFunctionToolCall


def _extract_tool_args(res):
    """Extract and JSON-decode the first function tool-call arguments from a Responses API result."""
    for item in res.output:
        if isinstance(item, ResponseFunctionToolCall):
            return json.loads(item.arguments)  # item.arguments is a JSON string
    raise ValueError("No tool_call found in response")


def function_to_map(results, bases, API_endpoint):
    """
    Convert tool-call results into a flat mapping keyed by "<base_key><index>".

    Parameters:
    results: List of OpenAI SDK results aligned with `bases` (same order).
    bases:   List of MatchedKey objects; `base.base_entity.key` is used as the key prefix.
    API_endpoint (str): "responses" or "completions" (controls how tool args are extracted).

    Returns:
    dict: Mapping like {"genre1": {...}, "genre2": {...}, "aggregateRating1": {...}}.
          If args contain a "comparisons" list, each element becomes a separate entry.
    """
    mapping = {}
    for base_obj, res in zip(bases, results):
        if API_endpoint == "completions":
            args = json.loads(res.choices[0].message.tool_calls[0].function.arguments)
        elif API_endpoint == "responses":
            args = _extract_tool_args(res)
        else:
            args = _extract_tool_args(res)

        key_name = base_obj.base_entity.key

        # 1) if it’s a list of comparisons, flatten it
        if "comparisons" in args and isinstance(args["comparisons"], list):
                for i, comp in enumerate(args["comparisons"], start=1):
                    # drop the "elementName" field if you don’t need it
                    entry = {k: v for k, v in comp.items() if k != "elementName"}
                    mapping[f"{key_name}{i}"] = entry

        # 2) otherwise it’s a single-value payload
        else:
            mapping[f"{key_name}1"] = args
    return mapping
