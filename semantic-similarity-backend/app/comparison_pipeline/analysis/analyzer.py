import time
from flask import current_app
from app.comparison_pipeline.analysis.rule_based.rule_engine import rule_based_response_collection, rule_based_applicable, rule_based_response
from app.comparison_pipeline.analysis.chatgpt.chatgpt_client import ChatGPTClient


class AnalyzerError(Exception):
    """Client-facing analysis error for unsupported methods or unexpected analysis failures."""
    pass


class Analyzer:
    """
     Produces an analysis_map for matched keys using rule-based logic, LLM, or both.

     Notes:
     - The returned `analysis_map` is keyed by "<base_key><index>" (1-based for list elements).
     """
    def __init__(self, config):
        """
        Parameters:
        config (Config): Comparison configuration (method, domain, detail, model, etc.).
        """
        self.config = config
        self.chatgpt: ChatGPTClient = current_app.extensions["chatgpt_client"]

    def execute(self, matched_keys: dict) -> tuple[dict, dict, float, float]:
        """
        Execute the analysis stage according to `config.method`.

        Parameters:
        matched_keys (dict): Mapping of base Entity -> MatchedKey.

        Returns:
        tuple:
          - analysis_map (dict): Mapping "<key><idx>" -> analysis payload (dict).
          - token_usage (dict): {"input": int, "output": int, "reasoning": int (optional)}.
          - rule_time (float): Rule-based execution time in seconds.
          - chatgpt_time (float): LLM execution time in seconds.

        Raises:
        AnalyzerError: If `config.method` is unknown.
        """
        method = self.config.method
        if method == "logic":
            return self._run_logic(matched_keys)
        elif method == "chatgpt":
            return self._run_chatgpt(matched_keys)
        elif method == "both":
            return self._run_both(matched_keys)
        else:
            raise AnalyzerError(f"Unknown analysis method: {method}")

    def _run_logic(self, matched_keys):
        """Rule-based only; returns error payload for non-applicable keys."""
        start = time.perf_counter()
        analysis_map = {}
        for base_ent, match_obj in matched_keys.items():
            if rule_based_applicable(match_obj):
                rb = rule_based_response(match_obj, self.config.detail)
                analysis_map.update(rb)
            else:
                # fallback text
                analysis_map[base_ent.key + "1"] = {
                    "error": "Rule-based logic not applicable"
                }
        rule_time = time.perf_counter() - start
        return analysis_map, {"input": 0, "output": 0, "reasoning": 0}, rule_time, 0.0

    def _run_chatgpt(self, matched_keys):
        """LLM-only; delegates all keys to ChatGPTClient.generate()."""
        start = time.perf_counter()
        analysis_map, token_usage = self.chatgpt.generate(
            matched_keys,
            domain=self.config.domain,
            detail=self.config.detail,
            model=self.config.model,
            reasoning_effort=self.config.reasoning_effort,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
            run_mode=self.config.run_mode
        )
        chatgpt_time = time.perf_counter() - start

        return analysis_map, token_usage, 0.0, chatgpt_time

    def _run_both(self, matched_keys):
        """Hybrid: rule-based for applicable keys, LLM for remaining keys; merges maps (rule overrides on conflicts)."""
        to_rule = {b: m for b, m in matched_keys.items() if rule_based_applicable(m)}
        to_llm = {b: m for b, m in matched_keys.items() if not rule_based_applicable(m)}

        start_rule = time.perf_counter()
        rb_map = rule_based_response_collection(to_rule, self.config.detail)
        rule_time = time.perf_counter() - start_rule

        start_cg = time.perf_counter()
        cg_map, token_usage = self.chatgpt.generate(
            to_llm,
            domain=self.config.domain,
            detail=self.config.detail,
            model=self.config.model,
            reasoning_effort=self.config.reasoning_effort,
            temperature=self.config.temperature,
            max_tokens=self.config.max_tokens,
            run_mode=self.config.run_mode
        )
        chatgpt_time = time.perf_counter() - start_cg

        # merge rule + LLM, letting rule responses win on overlaps
        analysis_map = {**cg_map, **rb_map}
        return analysis_map, token_usage, rule_time, chatgpt_time