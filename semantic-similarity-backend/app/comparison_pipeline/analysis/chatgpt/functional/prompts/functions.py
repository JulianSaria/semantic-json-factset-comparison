"""
Function schema + tool-choice generator (functional mode).

This module defines the *function/tool calling contract* for the "func" run mode. It
encodes the expected JSON output shape as a strict JSON Schema and exposes it to the
model via the OpenAI tool interface. The schema is selected along two axes:

1) **Detail level** (`short`, `moderate`, `swagger`, `detailed`, `in_depth`)
   - controls whether the model returns only counts, source-id lists, summaries,
     per-source explanations, and (for `swagger`) list-element indices.

2) **Base value type** (`SIMPLE` vs `LIST`)
   - SIMPLE/DICT base values return a single comparison object (per key).
   - LIST base values return an array `comparisons[]` with one object per base list element,
     each including `elementName` plus the same matched/semiMatched/mismatched structure.

API-shape differences are handled explicitly:
- **Chat Completions** uses `tools=[{"type":"function","function":{...}}]` and requires a
  structured `tool_choice` object naming the function.
- **Responses API** uses `tools=[{"type":"function","name":...,"parameters":...}]` and
  `tool_choice="required"` to force a tool call.

All schemas are defined with `additionalProperties: False` and `strict: True` so that the
model is constrained to exactly the expected keys and types. This stabilizes parsing and
keeps downstream transformations (`function_to_map`) deterministic.

The main entry point is `generate_function(...)`, which selects the correct tool schema
based on `(API_endpoint, base_type, detail)`. Tool-call enforcement is configured via
`generate_tool_choice(...)`.
"""

from app.model.MatchedKey import DataType

SHORT_SCHEMA = {
    "type": "object",
    "properties": {
        "matched": {
            "type": "integer",
            "description": "The number of times a matched value is semantically equivalent to the base value."
                           "If the matched value is a list, `matched` is counted if **any** of its items semantically "
                           "match the base value — extra items in the list are ignored. If the matched value is a "
                           "single item (e.g., string or dictionary), it is compared directly to the base value."
        },
        "semiMatched": {
            "type": "integer",
            "description": "The number of times a matched value is semantically close but include minor differences "
                           "to the base value. If the matched value is a list, `semiMatched` is counted if **any** of "
                           "its items partially match with base value — extra items in the list are ignored. If the "
                           "matched value is a single item (e.g., string or dictionary), it is compared directly to "
                           "the base value."
        },
        "mismatched": {
            "type": "integer",
            "description": "The number of times a matched value is semantically different from the base value. "
                           "This applies when the matched value (whether a list or not) does not contain any "
                           "item that matches or closely aligns with the base value."
        },
        "rating": {
            "type": ["string"],
            "enum": ["trustworthy", "partially trustworthy", "not trustworthy"],
            "description": "Overall trust assessment of the base value derived from the counts."
        }
    },
    "required": ["matched", "semiMatched", "mismatched", "rating"],
    "additionalProperties": False
}

MODERATE_SCHEMA = {
    "type": "object",
    "properties": {
        "matched": {
            "type": "object",
            "description": "Source_ids of matched values that are semantically equivalent to the base value.",
            "properties": {
                "sources": {"type": "array",
                            "description": "An array of matched objects' source_ids that where classified as "
                                           "`matched`. ",
                            "items": {"type": "integer"}},
            },
            "required": ["sources"],
            "additionalProperties": False
        },
        "semiMatched": {
            "type": "object",
            "description": "Source_ids of matched values that are largely similar to the base value "
                           "with minor differences.",
            "properties": {
                "sources": {"type": "array",
                            "description": "An array of matched objects' source_ids that where classified as "
                                           "`semiMatched`.",
                            "items": {"type": "integer"}},
            },
            "required": ["sources"],
            "additionalProperties": False
        },
        "mismatched": {
            "type": "object",
            "description": "Source_ids of matched values that are semantically different from the base value, "
                           "or empty matched values.",
            "properties": {
                "sources": {"type": "array",
                            "description": "An array of matched objects' source_ids that where classified as "
                                           "`mismatched`.",
                            "items": {"type": "integer"}},
            },
            "required": ["sources"],
            "additionalProperties": False
        },
        "rating": {
            "type": "string",
            "enum": ["trustworthy", "partially trustworthy", "not trustworthy"],
            "description": "Overall trust assessment of the base value derived from the classifications of the "
                           "matched values. "
        }
    },
    "required": ["matched", "semiMatched", "mismatched", "rating"],
    "additionalProperties": False
}

SWAGGER_SCHEMA = {
    "type": "object",
    "properties": {
        "matched": {
            "type": "object",
            "description": "Source_ids of matched values that are semantically equivalent to the base value.",
            "properties": {
                "sources": {"type": "array",
                            "description": "An array of matched objects' source_ids that where classified as "
                                           "`matched`. ",
                            "items": {"type": "integer"}},
                "indices": {"type": "array",
                            "description": "Zero-based indices aligned with `sources`. For each `sources[i]`, provide the index of the "
                                           "single list element that justified the `matched` classification. Use `-1` if the "
                                           "matched value is not a list/array or no element qualifies.\n\n"
                                           "Example: `matched.sources = [1, 4]`, `matched.indices = [0, 2]` means source_id 1 matched via "
                                           "its 1st element (index 0) and source_id 4 matched via its 3rd element (index 2).",
                            "items": {"type": "integer", "minimum": -1}},
            },
            "required": ["sources", "indices"],
            "additionalProperties": False,
            "x-note": "`matched.indices` must have the same length and order as `matched.sources`."
        },
        "semiMatched": {
            "type": "object",
            "description": "Source_ids of matched values that are largely similar to the base value "
                           "with minor differences.",
            "properties": {
                "sources": {"type": "array",
                            "description": "An array of matched objects' source_ids that where classified as "
                                           "`semiMatched`.",
                            "items": {"type": "integer"}},
            },
            "required": ["sources"],
            "additionalProperties": False
        },
        "mismatched": {
            "type": "object",
            "description": "Source_ids of matched values that are semantically different from the base value, "
                           "or empty matched values.",
            "properties": {
                "sources": {"type": "array",
                            "description": "An array of matched objects' source_ids that where classified as "
                                           "`mismatched`.",
                            "items": {"type": "integer"}},
            },
            "required": ["sources"],
            "additionalProperties": False
        },
        "rating": {
            "type": "string",
            "enum": ["trustworthy", "partially trustworthy", "not trustworthy"],
            "description": "Overall trust assessment of the base value derived from the classifications of the "
                           "matched values. "
        }
    },
    "required": ["matched", "semiMatched", "mismatched", "rating"],
    "additionalProperties": False
}

DETAILED_SCHEMA = {
    "type": "object",
    "properties": {
        "matched": {
            "type": "object",
            "description": "Source_ids of matched values that are semantically equivalent to the base value.",
            "properties": {
                "sources": {"type": "array",
                            "description": "An array of matched objects' source_ids that where classified as "
                                           "`matched`. ",
                            "items": {"type": "integer"}},
                "summary": {"type": "string",
                            "description": "Summary (max 2 sentences) highlighting prominent matched cases and "
                                           "interesting matched edge cases."}
            },
            "required": ["sources", "summary"],
            "additionalProperties": False
        },
        "semiMatched": {
            "type": "object",
            "description": "Source_ids of matched values that are largely similar to the base value "
                           "with minor differences.",
            "properties": {
                "sources": {"type": "array",
                            "description": "An array of matched objects' source_ids that where classified as "
                                           "`semiMatched`. ",
                            "items": {"type": "integer"}},
                "summary": {"type": "string",
                            "description": "Summary (max 2 sentences) highlighting prominent semiMatched cases and "
                                           "interesting semiMatched edge cases."}
            },
            "required": ["sources", "summary"],
            "additionalProperties": False
        },
        "mismatched": {
            "type": "object",
            "description": "Source_ids of matched values that are semantically different from the base value, "
                           "or empty matched values.",
            "properties": {
                "sources": {"type": "array",
                            "description": "An array of matched objects' source_ids that where classified as "
                                           "`mismatched`. ",
                            "items": {"type": "integer"}},
                "summary": {"type": "string",
                            "description": "Summary (max 2 sentences) highlighting prominent mismatched cases and "
                                           "interesting mismatched edge cases."}
            },
            "required": ["sources", "summary"],
            "additionalProperties": False
        },
        "rating": {
            "type": "string",
            "enum": ["trustworthy", "partially trustworthy", "not trustworthy"],
            "description": "Overall trust assessment of the base value derived from the classifications of the "
                           "matched values. "
        },
        "justification": {
            "type": "string",
            "description": "Justify the selected `rating` in at most 2 sentences, explicitly linking it to the "
                           "observed classifications. "
        }
    },
    "required": ["matched", "semiMatched", "mismatched", "rating", "justification"],
    "additionalProperties": False
}

IN_DEPTH_SCHEMA = {
    "type": "object",
    "properties": {
        "matched": {
            "type": "object",
            "description": "Source_ids of matched values that are semantically equivalent to the base value, "
                           "and their explanation.",
            "properties": {
                "sources": {"type": "array",
                            "description": "Array of sources classified as `matched`. Each item contains the "
                                           "source_id of the matched object and a one-sentence explanation for its "
                                           "categorization.",
                            "items": {"type": "object",
                                      "properties": {
                                          "source": {"type": "integer",
                                                     "description": "The source_id of the matched object."
                                                     },
                                          "explanation": {"type": "string",
                                                          "description": "One-sentence explanation of why this "
                                                                         "source_id was classified as `matched` "
                                                                         "relative to the base value."}
                                      },
                                      "required": ["source", "explanation"],
                                      "additionalProperties": False
                                      }
                            },
                "summary": {"type": "string",
                            "description": "Summary (max 2 sentences) highlighting prominent matched cases and "
                                           "interesting matched edge cases."}
            },
            "required": ["sources", "summary"],
            "additionalProperties": False
        },
        "semiMatched": {
            "type": "object",
            "description": "Source_ids of matched values that are largely similar to the base value "
                           "with minor differences, and their explanations.",
            "properties": {
                "sources": {"type": "array",
                            "description": "Array of sources classified as `semiMatched`. Each item contains the "
                                           "source_id of the matched object and a one-sentence explanation for its "
                                           "categorization.",
                            "items": {"type": "object",
                                      "properties": {
                                          "source": {"type": "integer",
                                                     "description": "The source_id of the matched object."
                                                     },
                                          "explanation": {"type": "string",
                                                          "description": "One-sentence explanation of why this "
                                                                         "source_id was classified as `semiMatched` "
                                                                         "relative to the base value."}
                                      },
                                      "required": ["source", "explanation"],
                                      "additionalProperties": False
                                      }
                            },
                "summary": {"type": "string",
                            "description": "Summary (max 2 sentences) highlighting prominent semiMatched cases and "
                                           "interesting semiMatched edge cases."}
            },
            "required": ["sources", "summary"],
            "additionalProperties": False
        },
        "mismatched": {
            "type": "object",
            "description": "Source_ids of matched values that are semantically different from the base value, "
                           "or empty matched values, and their explanations.",
            "properties": {
                "sources": {"type": "array",
                            "description": "Array of sources classified as `mismatched`. Each item contains the "
                                           "source_id of the matched object and a one-sentence explanation for its "
                                           "categorization.",
                            "items": {"type": "object",
                                      "properties": {
                                          "source": {"type": "integer",
                                                     "description": "The source_id of the matched object."
                                                     },
                                          "explanation": {"type": "string",
                                                          "description": "One-sentence explanation of why this "
                                                                         "source_id was classified as `mismatched` "
                                                                         "relative to the base value."}
                                      },
                                      "required": ["source", "explanation"],
                                      "additionalProperties": False
                                      }
                            },
                "summary": {"type": "string",
                            "description": "Summary (max 2 sentences) highlighting prominent mismatched cases and "
                                           "interesting mismatched edge cases."}
            },
            "required": ["sources", "summary"],
            "additionalProperties": False
        },
        "rating": {
            "type": "string",
            "enum": ["trustworthy", "partially trustworthy", "not trustworthy"],
            "description": "Overall trust assessment of the base value derived from the classifications of "
                           "the matched values."
        },
        "justification": {
            "type": "string",
            "description": "Justify the selected `rating` in at most 2 sentences, explicitly linking it to the "
                           "observed classifications."
        }
    },
    "required": ["matched", "semiMatched", "mismatched", "rating", "justification"],
    "additionalProperties": False
}

SHORT_SCHEMA_LIST = {
    "type": "object",
    "properties": {
        "elementName": {
            "type": "string",
            "description": "The exact 'name' (or other identifier) of the base list element that this comparison "
                           "refers to."
        },
        "matched": {
            "type": "integer",
            "description": "The number of times a matched value is semantically equivalent to the `elementName`. "
                           "If the matched value is a list, matched is counted if any of its items semantically "
                           "match the base value — extra items are ignored. If the matched value is a single "
                           "item (e.g., string or dictionary), it is compared directly to the `elementName`."
        },
        "semiMatched": {
            "type": "integer",
            "description": "The number of times a matched value is semantically close but include minor differences "
                           "to the `elementName`. If the matched value is a list, semiMatched is counted if any of "
                           "its items partially match the base value — extra items are ignored. If the matched value "
                           "is a single item (e.g., string or dictionary), it is compared directly to the "
                           "`elementName`. "
        },
        "mismatched": {
            "type": "integer",
            "description": "The number of times a matched value is semantically different from the `elementName`. "
                           "This applies when the matched value (whether a list or not) does not contain any "
                           "item that matches or closely aligns with the `elementName`."
        },
        "rating": {
            "type": ["string"],
            "enum": ["trustworthy", "partially trustworthy", "not trustworthy"],
            "description": "Overall trust assessment of the `elementName` derived from the counts."
        }
    },
    "required": ["elementName", "matched", "semiMatched", "mismatched", "rating"],
    "additionalProperties": False
}

MODERATE_SCHEMA_LIST = {
    "type": "object",
    "properties": {
        "elementName": {
            "type": "string",
            "description": "The exact 'name' (or other identifier) of the base list element that this comparison "
                           "refers to. "
        },
        "matched": {
            "type": "object",
            "description": "Source_ids of matched values that are semantically equivalent to this JSON object's "
                           "`elementName`.",
            "properties": {
                "sources": {"type": "array",
                            "description": "An array of matched objects' source_ids that where classified as "
                                           "`matched`. ",
                            "items": {"type": "integer"}},
            },
            "required": ["sources"],
            "additionalProperties": False
        },
        "semiMatched": {
            "type": "object",
            "description": "Source_ids of matched values that are largely similar to this JSON object's `elementName` "
                           "with minor differences.",
            "properties": {
                "sources": {"type": "array",
                            "description": "An array of matched objects' source_ids that where classified as "
                                           "`semiMatched`.",
                            "items": {"type": "integer"}},
            },
            "required": ["sources"],
            "additionalProperties": False
        },
        "mismatched": {
            "type": "object",
            "description": "Source_ids of matched values that are semantically different from this JSON object's "
                           "`elementName`, or empty values.",
            "properties": {
                "sources": {"type": "array",
                            "description": "An array of matched objects' source_ids that where classified as "
                                           "`mismatched`.",
                            "items": {"type": "integer"}},
            },
            "required": ["sources"],
            "additionalProperties": False
        },
        "rating": {
            "type": "string",
            "enum": ["trustworthy", "partially trustworthy", "not trustworthy"],
            "description": "Overall trust assessment of the `elementName` derived from the classifications of "
                           "the matched values."
        }
    },
    "required": ["elementName", "matched", "semiMatched", "mismatched", "rating"],
    "additionalProperties": False
}

SWAGGER_SCHEMA_LIST = {
    "type": "object",
    "properties": {
        "elementName": {
            "type": "string",
            "description": "The exact 'name' (or other identifier) of the base list element that this comparison "
                           "refers to. "
        },
        "matched": {
            "type": "object",
            "description": "Source_ids of matched values that are semantically equivalent to this JSON object's "
                           "`elementName`.",
            "properties": {
                "sources": {"type": "array",
                            "description": "An array of matched objects' source_ids that where classified as "
                                           "`matched`. ",
                            "items": {"type": "integer"}},
                "indices": {"type": "array",
                            "description": "Zero-based indices aligned with `sources`. For each `sources[i]`, provide the index of the "
                                           "single list element that justified the `matched` classification. Use `-1` if the "
                                           "matched value is not a list/array or no element qualifies.\n\n"
                                           "Example: `matched.sources = [1, 4]`, `matched.indices = [0, 2]` means source_id 1 matched via "
                                           "its 1st element (index 0) and source_id 4 matched via its 3rd element (index 2).",
                            "items": {"type": "integer", "minimum": -1}},
            },
            "required": ["sources", "indices"],
            "additionalProperties": False,
            "x-note": "`matched.indices` must have the same length and order as `matched.sources`."
        },
        "semiMatched": {
            "type": "object",
            "description": "Source_ids of matched values that are largely similar to this JSON object's `elementName` "
                           "with minor differences.",
            "properties": {
                "sources": {"type": "array",
                            "description": "An array of matched objects' source_ids that where classified as "
                                           "`semiMatched`.",
                            "items": {"type": "integer"}},
            },
            "required": ["sources"],
            "additionalProperties": False
        },
        "mismatched": {
            "type": "object",
            "description": "Source_ids of matched values that are semantically different from this JSON object's "
                           "`elementName`, or empty values.",
            "properties": {
                "sources": {"type": "array",
                            "description": "An array of matched objects' source_ids that where classified as "
                                           "`mismatched`.",
                            "items": {"type": "integer"}},
            },
            "required": ["sources"],
            "additionalProperties": False
        },
        "rating": {
            "type": "string",
            "enum": ["trustworthy", "partially trustworthy", "not trustworthy"],
            "description": "Overall trust assessment of the `elementName` derived from the classifications of "
                           "the matched values."
        }
    },
    "required": ["elementName", "matched", "semiMatched", "mismatched", "rating"],
    "additionalProperties": False
}

DETAILED_SCHEMA_LIST = {
    "type": "object",
    "properties": {
        "elementName": {
            "type": "string",
            "description": "The exact 'name' (or other identifier) of the base list element that this comparison "
                           "refers to. "
        },
        "matched": {
            "type": "object",
            "description": "Source_ids of matched values that are semantically equivalent to this JSON object's "
                           "`elementName`.",
            "properties": {
                "sources": {"type": "array",
                            "description": "An array of matched objects' source_ids that where classified as "
                                           "`matched`. ",
                            "items": {"type": "integer"}},
                "summary": {"type": "string",
                            "description": "Summary (max 2 sentences) highlighting prominent matched cases for the "
                                           "`elementName`. "
                            }
            },
            "required": ["sources", "summary"],
            "additionalProperties": False
        },
        "semiMatched": {
            "type": "object",
            "description": "Source_ids of matched values that are largely similar to this JSON object's `elementName` "
                           "with minor differences.",
            "properties": {
                "sources": {"type": "array",
                            "description": "An array of matched objects' source_ids that where classified as "
                                           "`semiMatched`.",
                            "items": {"type": "integer"}},
                "summary": {"type": "string",
                            "description": "Summary (max 2 sentences) highlighting prominent semiMatched cases for the "
                                           "`elementName`."}
            },
            "required": ["sources", "summary"],
            "additionalProperties": False
        },
        "mismatched": {
            "type": "object",
            "description": "Source_ids of matched values that are semantically different from this JSON object's "
                           "`elementName`, or empty values.",
            "properties": {
                "sources": {"type": "array",
                            "description": "An array of matched objects' source_ids that where classified as "
                                           "`mismatched`. ",
                            "items": {"type": "integer"}},
                "summary": {"type": "string",
                            "description": "Summary (max 2 sentences) highlighting prominent mismatched cases for the "
                                           "`elementName`."}
            },
            "required": ["sources", "summary"],
            "additionalProperties": False
        },
        "rating": {
            "type": "string",
            "enum": ["trustworthy", "partially trustworthy", "not trustworthy"],
            "description": "Overall trust assessment of the `elementName` derived from the classifications of "
                           "the matched values."
        },
        "justification": {
            "type": "string",
            "description": "Justify the selected `rating` in at most 2 sentences, explicitly linking it to the "
                           "observed classifications. "
        }
    },
    "required": ["elementName", "matched", "semiMatched", "mismatched", "rating", "justification"],
    "additionalProperties": False
}

IN_DEPTH_SCHEMA_LIST = {
    "type": "object",
    "properties": {
        "elementName": {
            "type": "string",
            "description": "The exact 'name' (or other identifier) of the base list element that this comparison "
                           "refers to. "
        },
        "matched": {
            "type": "object",
            "description": "Source_ids of matched values that are semantically equivalent to this JSON object's "
                           "`elementName`, and their explanations.",
            "properties": {
                "sources": {"type": "array",
                            "description": "Array of sources classified as `matched`. Each item contains the "
                                           "source_id of the matched object and a one-sentence explanation for its "
                                           "categorization.",
                            "items": {"type": "object",
                                      "properties": {
                                          "source": {"type": "integer",
                                                     "description": "The source_id of the matched object. "
                                                     },
                                          "explanation": {"type": "string",
                                                          "description": "One-sentence explanation of why this "
                                                                         "source_id was classified as `matched` "
                                                                         "relative to the base value."}
                                      },
                                      "required": ["source", "explanation"],
                                      "additionalProperties": False
                                      }
                            },
                "summary": {"type": "string",
                            "description": "Summary (max 2 sentences) highlighting prominent matched cases for the "
                                           "`elementName`. "}
            },
            "required": ["sources", "summary"],
            "additionalProperties": False
        },
        "semiMatched": {
            "type": "object",
            "description": "Source_ids of matched values that are largely similar to this JSON object's `elementName` "
                           "with minor differences, and their explanations.",
            "properties": {
                "sources": {"type": "array",
                            "description": "Array of sources classified as `semiMatched`. Each item contains the "
                                           "source_id of the matched object and a one-sentence explanation for its "
                                           "categorization.",
                            "items": {"type": "object",
                                      "properties": {
                                          "source": {"type": "integer",
                                                     "description": "The source_id of the matched object. "
                                                     },
                                          "explanation": {"type": "string",
                                                          "description": "One-sentence explanation of why this "
                                                                         "source_id was classified as `semiMatched` "
                                                                         "relative to the base value."}
                                      },
                                      "required": ["source", "explanation"],
                                      "additionalProperties": False
                                      }
                            },
                "summary": {"type": "string",
                            "description": "Summary (max 2 sentences) highlighting prominent semiMatched cases for the "
                                           "`elementName`. "}
            },
            "required": ["sources", "summary"],
            "additionalProperties": False
        },
        "mismatched": {
            "type": "object",
            "description": "Source_ids of matched values that are semantically different from this JSON object's "
                           "`elementName`, or empty values, and their explanations.",
            "properties": {
                "sources": {"type": "array",
                            "description": "Array of sources classified as `mismatched`. Each item contains the "
                                           "source_id of the matched object and a one-sentence explanation for its "
                                           "categorization.",
                            "items": {"type": "object",
                                      "properties": {
                                          "source": {"type": "integer",
                                                     "description": "The source_id of the matched object. "
                                                     },
                                          "explanation": {"type": "string",
                                                          "description": "One-sentence explanation of why this "
                                                                         "source_id was classified as `mismatched` "
                                                                         "relative to the base value."}
                                      },
                                      "required": ["source", "explanation"],
                                      "additionalProperties": False
                                      }
                            },
                "summary": {"type": "string",
                            "description": "Summary (max 2 sentences) highlighting prominent mismatched cases for the "
                                           "`elementName`. "}
            },
            "required": ["sources", "summary"],
            "additionalProperties": False
        },
        "rating": {
            "type": "string",
            "enum": ["trustworthy", "partially trustworthy", "not trustworthy"],
            "description": "Overall trust assessment of the `elementName` derived from the classifications of "
                           "the matched values."
        },
        "justification": {
            "type": "string",
            "description": "Justify the selected `rating` in at most 2 sentences, explicitly linking it to the "
                           "observed classifications. "
        }
    },
    "required": ["elementName", "matched", "semiMatched", "mismatched", "rating", "justification"],
    "additionalProperties": False
}

SCHEMA_BY_DETAIL_SIMPLE = {
    "short": SHORT_SCHEMA,
    "moderate": MODERATE_SCHEMA,
    "swagger": SWAGGER_SCHEMA,
    "detailed": DETAILED_SCHEMA,
    "in_depth": IN_DEPTH_SCHEMA,
}

SCHEMA_BY_DETAIL_LIST = {
    "short": SHORT_SCHEMA_LIST,
    "moderate": MODERATE_SCHEMA_LIST,
    "swagger": SWAGGER_SCHEMA_LIST,
    "detailed": DETAILED_SCHEMA_LIST,
    "in_depth": IN_DEPTH_SCHEMA_LIST,
}


def simple_base_responses(detail):
    return [{
        "name": "get_comparison",
        "type": "function",
        "description": "Retrieves the comparison JSON object.",
        "parameters": SCHEMA_BY_DETAIL_SIMPLE.get(detail, "short"),
        "strict": True
    }]


def list_base_responses(detail):
    return [{
        "type": "function",
        "name": "get_comparison",
        "description": "Retrieves comparison objects for a list base value, in order.",
        "parameters": {
            "type": "object",
            "properties": {
                "comparisons": {
                    "type": "array",
                    "description": "A comparison object for each list element.",
                    "items": SCHEMA_BY_DETAIL_LIST.get(detail, "short")
                }
            },
            "required": ["comparisons"],
            "additionalProperties": False
        },
        "strict": True
    }]


def simple_base_completions(detail):
    return [{
        "type": "function",
        "function": {
            "name": "get_comparison",
            "description": "Retrieves the comparison JSON object.",
            "parameters": SCHEMA_BY_DETAIL_SIMPLE.get(detail, "short"),
            "strict": True
        }
    }]


def list_base_completions(detail):
    return [{
        "type": "function",
        "function": {
            "name": "get_comparison",
            "description": "Retrieves comparison objects for a list base value, in order.",
            "parameters": {
                "type": "object",
                "properties": {
                    "comparisons": {
                        "type": "array",
                        "description": "A comparison object for each list element.",
                        "items": SCHEMA_BY_DETAIL_LIST.get(detail, "short")
                    }
                },
                "required": ["comparisons"],
                "additionalProperties": False
            },
            "strict": True
        }
    }]


def generate_tool_choice_completions():
    return {
        "type": "function",
        "function": {"name": "get_comparison"}
    }


def generate_function(detail, base_type, api_endpoint):
    """Return the tool schema for the given detail level, base type, and API family."""
    if api_endpoint == "completions":
        if base_type == DataType.LIST:
            return list_base_completions(detail)
        else:
            return simple_base_completions(detail)
    elif api_endpoint == "responses":
        if base_type == DataType.LIST:
            return list_base_responses(detail)
        else:
            return simple_base_responses(detail)
    else:
        if base_type == DataType.LIST:
            return list_base_completions(detail)
        else:
            return simple_base_completions(detail)


def generate_tool_choice(api_endpoint):
    """Return tool_choice that forces the model to call the tool for the given API family."""
    if api_endpoint == "completions":
        return generate_tool_choice_completions()
    elif api_endpoint == "responses":
        return "required"
    else:
        return generate_tool_choice_completions()
