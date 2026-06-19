import json
from flask import Blueprint, request, Response, jsonify, current_app
from app.services.compare_service import CompareService, CompareError
from app.comparison_pipeline.dto.config import Config
from app.utils.save_output_as_file import save_output_as_file

compare_full_bp = Blueprint('compare_full_bp', __name__)


@compare_full_bp.route('/compare/full', methods=['POST'])
def compare_files_full():
    """
    Compare JSON objects provided in the request body.

    Expects a JSON-LD payload with an '@graph' array (>=2 items): first is base, rest are secondaries.
    Returns: {"transformed": ..., "localMissing": ..., "metrics": ... (optional)}
    """
    try:
        config = Config.from_request(request.args)
        body = request.get_json()

        base_json, secondary_jsons = extract_jsons_from_body(body)

        result, local_missing, metrics = CompareService.run(base_json, secondary_jsons, config)

        resp = {"transformed": result, "localMissing": local_missing}
        if config.metrics_enabled:
            resp["metrics"] = metrics
        final_response = json.dumps(resp, ensure_ascii=False, indent=2, sort_keys=False)

        if current_app.config.get("EXPORT_COMPARE_OUTPUT"):
            save_output_as_file(result, final_response, config)

        return Response(final_response, mimetype="application/json"), 200

    except CompareError as e:
        return jsonify({"error": str(e)}), e.status_code


def extract_jsons_from_body(body):
    """
    Extract base and secondary JSON objects from a JSON-LD body.

    Expected format:
    - body["@graph"] must be a list with at least two items.
      The first item is treated as base_json; remaining items are secondary_jsons.

    Parameters:
    body (dict): Parsed JSON request body.

    Returns:
    tuple: (base_json (dict), secondary_jsons (list[dict]))

    Raises:
    CompareError: If '@graph' is missing, invalid, or contains fewer than two objects.
    """
    graph_items = body.get("@graph", [])

    if not graph_items:
        return jsonify({"error": "'@graph' field is required."}), 400

    if not isinstance(graph_items, list):
        return jsonify({"error": "'@graph' must be an array."}), 400

    if len(graph_items) < 2:
        return jsonify({"error": "'@graph' must contain at least two JSON objects."}), 422

    base_json = graph_items[0]

    secondary_jsons = graph_items[1:]
    return base_json, secondary_jsons