import time
from flask import current_app
from app.comparison_pipeline.key_matching.matcher import match_multiple_secondaries
from app.comparison_pipeline.analysis.analyzer import Analyzer
from app.comparison_pipeline.transformations.json_to_analysis_json import transform_to_json_response
from app.swagger.transform_to_swagger_response import transform_to_swagger_response
from app.comparison_pipeline.metrics.metric_calculator import MetricsCalculator
from app.swagger.resolve_mid import get_mid_from_name_and_type


class CompareErrorSwagger(Exception):
    """
    Exception raised by the CompareServiceSwagger to signal
    client-facing errors with an HTTP status code and optional payload.
    """
    def __init__(self, message, status_code=400, payload=None):
        super().__init__(message)
        self.message = message
        self.status_code = status_code
        self.payload = payload or {}

    def to_dict(self):
        data = {"error": self.message}
        data.update(self.payload)
        return data

    def __str__(self):
        return self.message


class CompareServiceSwagger:
    """
    Service that runs the semantic comparison pipeline and returns a Swagger-style response.

    Pipeline stages:
    0) MID resolution using Google API (based on base/secondary name + @type)
    1) Entity conversion (Normalizer/EntityFactory)
    2) Key matching across secondaries
    3) Analysis (rule-based and/or LLM depending on config)
    4) Transform into analysis JSON response
    5) Metrics calculation (timing + token usage)
    6) Transform into Swagger response template

    Notes:
    - Requires `GOOGLE_API_KEY` in `current_app.config`.
    """
    @staticmethod
    def run(base_json, secondary_jsons, config):
        """
        Run the Swagger comparison pipeline.

        Parameters:
        base_json (dict): Base input JSON object. Must contain keys 'data' and 'source'.
        secondary_jsons (list[dict]): List of secondary JSON objects. Each must contain 'data' and 'source'.
        config (Config): Request configuration controlling filter/detail/model/method, etc.

        Returns:
        tuple: (swagger_response (dict), metrics (dict))
            - swagger_response: Swagger-style API response.
            - metrics: Timing/token metrics computed by MetricsCalculator.

        Raises:
        CompareErrorSwagger: If required keys are missing, MID resolution fails, or configuration is incomplete.
        KeyError: If required dependencies are missing from the Flask app context (e.g., 'entity_factory').
        """
        if "data" not in base_json:
            raise CompareErrorSwagger(message=f"Base JSON is missing 'data' field.", status_code=422)
        if "source" not in base_json:
            raise CompareErrorSwagger(message=f"Base JSON is missing 'source' field.", status_code=422)

        for i, obj in enumerate(secondary_jsons, start=1):
            if "data" not in obj:
                raise CompareErrorSwagger(message=f"Secondary JSON #{i} is missing 'data' field.", status_code=422)
            if "source" not in obj:
                raise CompareErrorSwagger(message=f"Secondary JSON #{i} is missing 'source' field.", status_code=422)

        # 0) swagger (MID extraction)
        base_data = base_json.get("data", {})
        base_name = next(
            (v for k, v in base_data.items() if k.lower() == "name"),
            None
        )
        if base_name is None:
            raise CompareErrorSwagger(message="Base JSON is missing 'name' field inside it's 'data' field.", status_code=422)

        base_type = base_json.get("data", {}).get("@type", None)

        secondary_names = []
        for i, j in enumerate(secondary_jsons, start=1):
            sec_name = next(
                (v for k, v in j.get("data", {}).items() if k.lower() == "name"),
                None
            )
            if sec_name is None:
                raise CompareErrorSwagger(
                    message=f"Secondary JSON #{i} is missing 'name' field inside its 'data' field.",
                    status_code=422
                )
            secondary_names.append(sec_name)

        secondary_types = [j.get("data", {}).get("@type", None) for j in secondary_jsons]

        google_api_key = current_app.config.get("GOOGLE_API_KEY")
        if not google_api_key:
            raise CompareErrorSwagger(message="Google API key missing from app config", status_code=502)

        mid = get_mid_from_name_and_type(base_name, base_type, secondary_names, secondary_types, google_api_key)

        if mid is None:
            raise CompareErrorSwagger(message="Error during MID creation", status_code=400)
        if len(mid) > 1:
            raise CompareErrorSwagger(
                message="MIDs are different, no comparable factset",
                status_code=422,
                payload={"mids_found": list(mid)}
            )
        else:
            mid = list(mid)[0]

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

        # 6) swagger
        transformed_swagger = transform_to_swagger_response(transformed, matched, local_missing,
                                                            sec_entities, mid)

        return transformed_swagger, metrics
