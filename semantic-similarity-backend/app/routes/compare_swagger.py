import json
from flask import Blueprint, request, Response, jsonify, current_app
from app.services.compare_service_swagger import CompareServiceSwagger, CompareErrorSwagger
from app.routes.compare_full import extract_jsons_from_body
from app.comparison_pipeline.dto.config import Config
from app.utils.save_output_as_file import save_output_as_file

compare_swagger_bp = Blueprint('compare_swagger_bp', __name__)


@compare_swagger_bp.route('/compare/swagger', methods=['POST'])
def compare_files_swagger():
    """
    Generate a Swagger-style response for JSON-LD input.

    Expects JSON body with '@graph' (>=2): first base, rest secondaries.
    Returns: {"swagger": ..., "metrics": ... (optional)}.
    """
    try:
        config = Config.from_request(request.args)

        # Force Swagger detail level for this endpoint
        config.detail = "swagger"

        body = request.get_json()
        base_json, secondary_jsons = extract_jsons_from_body(body)

        result, metrics = CompareServiceSwagger.run(base_json, secondary_jsons, config)
        resp = {"swagger": result}
        if config.metrics_enabled:
            resp["metrics"] = metrics
        body = json.dumps(resp, ensure_ascii=False, indent=2, sort_keys=False)

        if current_app.config.get("EXPORT_COMPARE_OUTPUT"):
            save_output_as_file(result, body, config)

        return Response(body, mimetype="application/json"), 200

    except CompareErrorSwagger as e:
        return jsonify(e.to_dict()), e.status_code
