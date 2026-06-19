from typing import Dict, Any
from flask import current_app


class MetricsCalculator:
    @staticmethod
    def compute(
        total_time: float,
        normalization: float,
        matching: float,
        rule: float,
        chatgpt: float,
        token_usage: Dict[str, int],
        model: str
    ) -> Dict[str, Any]:
        """
        Build the metrics dict:
          - round all times to milliseconds precision
          - pull input/output tokens
          - compute cost using per-model pricing in app.config["MODEL_PRICING"]
        """
        in_tokens  = token_usage.get("input", 0)
        out_tokens = token_usage.get("output", 0)
        reasoning_tokens = token_usage.get("reasoning", 0)

        pricing = current_app.config.get("MODEL_PRICING", {})
        in_cost, out_cost = pricing.get(model, (0.0, 0.0))

        cost = round(
            (in_tokens  / 1_000_000) * in_cost +
            (out_tokens / 1_000_000) * out_cost,
            4
        )

        return {
            "total_time":           round(total_time,       3),
            "normalization_time":   round(normalization,    3),
            "key_matching_time":    round(matching,         3),
            "rule_based_time":      round(rule,             3),
            "chatgpt_time":         round(chatgpt,          3),
            "input_tokens":         in_tokens,
            "output_tokens":        out_tokens,
            "reasoning_tokens":     reasoning_tokens,
            "cost_dollars":         cost,
        }