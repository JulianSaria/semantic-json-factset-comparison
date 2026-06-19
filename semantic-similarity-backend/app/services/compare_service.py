import time
from flask import current_app
from app.comparison_pipeline.key_matching.matcher import match_multiple_secondaries
from app.comparison_pipeline.analysis.analyzer import Analyzer
from app.comparison_pipeline.transformations.json_to_analysis_json import transform_to_json_response
from app.comparison_pipeline.metrics.metric_calculator import MetricsCalculator


class CompareError(Exception):
    """
    Exception raised by the CompareService to signal
    client‐facing errors with a specific HTTP status code.
    """
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code

    def __str__(self):
        return self.message


class CompareService:
    """
    Service that executes the semantic comparison pipeline for a base JSON against secondary JSONs.

    Pipeline stages:
    1) Entity conversion (Normalizer/EntityFactory)
    2) Key matching
    3) Value-level analysis (rule-based and/or LLM depending on config)
    4) Response transformation into API JSON output format
    5) Metrics calculation (timing + token usage)
    """
    @staticmethod
    def run(base_json, secondary_jsons, config):
        """
        Run the comparison pipeline.

        Parameters:
        base_json (dict): Base input JSON object. Must contain keys 'data' and 'source'.
        secondary_jsons (list[dict]): List of secondary JSON objects. Each must contain 'data' and 'source'.
        config (Config): Request configuration controlling filter/detail/model/method, etc.

        Returns:
        tuple: (transformed (dict), local_missing, metrics (dict))
            - transformed: Final transformed API response.
            - local_missing: Output from key matching stage indicating missing local values (type depends on matcher).
            - metrics: Timing/token metrics computed by MetricsCalculator.

        Raises:
        CompareError: If required keys are missing in base or secondary JSON inputs.
        KeyError: If required dependencies are missing from `current_app.extensions` (e.g., 'entity_factory').
        """
        if "data" not in base_json:
            raise CompareError(message=f"Base JSON is missing 'data' field.", status_code=422)
        if "source" not in base_json:
            raise CompareError(message=f"Base JSON is missing 'source' field.", status_code=422)

        for i, obj in enumerate(secondary_jsons, start=1):
            if "data" not in obj:
                raise CompareError(message=f"Secondary JSON #{i} is missing 'data' field.", status_code=422)
            if "source" not in obj:
                raise CompareError(message=f"Secondary JSON #{i} is missing 'source' field.", status_code=422)

        # 1) entity_conversion
        t0 = time.perf_counter()
        entity_factory = current_app.extensions["entity_factory"]
        o_entities = entity_factory.from_json(base_json["data"], base_json.get("source", "unknown source"), config.filter)
        sec_entities = [entity_factory.from_json(j["data"], j.get("source", "unknown source"), config.filter) for j in secondary_jsons]
        norm_time = time.perf_counter() - t0

        # 2) key_matching
        t0 = time.perf_counter()
        matched, local_missing = match_multiple_secondaries(o_entities, sec_entities, config.detail)
        match_time = time.perf_counter() - t0

        # 3) analysis
        analyzer = Analyzer(config)
        analysis_map, token_usage, rule_time, chatgpt_time = analyzer.execute(matched)

        # 4) transformations
        transformed = transform_to_json_response(matched, analysis_map, config.detail)

        # 5) metrics
        metrics = MetricsCalculator.compute(
            total_time=norm_time + match_time + rule_time + chatgpt_time,
            normalization=norm_time,
            matching=match_time,
            rule=rule_time,
            chatgpt=chatgpt_time,
            token_usage=token_usage,
            model=config.model
        )

        return transformed, local_missing, metrics
