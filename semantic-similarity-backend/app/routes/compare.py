import json
from flask import Blueprint, request, Response, jsonify, session, current_app
from app.services.compare_service import CompareService, CompareError
from app.infrastructure.session_store import SessionStore, SessionStoreError
from app.comparison_pipeline.dto.config import Config
from app.utils import save_output_as_file

compare_bp = Blueprint('compare_bp', __name__)


@compare_bp.route('/compare', methods=['GET'])
def compare_files():
    """
    Compare previously uploaded base/secondary JSONs stored in the session.

    Reads query params via `Config.from_request`, reuses a cached result if the config
    matches, otherwise runs `CompareService` and stores the result back in the session.

    Returns: {"transformed": ..., "localMissing": ..., "metrics": ... (optional)}
    """
    store = SessionStore(session)

    try:
        config = Config.from_request(request.args)
        cached = store.get_analysis_if_matching(config)
        if cached:
            resp = {"transformed": cached["transformed"]}
            if config.metrics_enabled:
                resp["metrics"] = cached.get("metrics", {})
            return jsonify(resp), 200

        base_filename, base_json, secondary_filenames, secondary_jsons = store.load_uploaded_files()
        result, local_missing, metrics = CompareService.run(base_json, secondary_jsons, config)
        store.save_analysis(result, config, metrics)

        resp = {"transformed": result, "localMissing": local_missing}
        if config.metrics_enabled:
            resp["metrics"] = metrics

        if current_app.config.get("EXPORT_COMPARE_OUTPUT"):
            save_output_as_file(result, resp, config)

        body = json.dumps(resp, ensure_ascii=False, indent=2, sort_keys=False)
        return Response(body, mimetype="application/json"), 200

    except SessionStoreError as e:
        return jsonify({"error": str(e)}), e.status_code

    except CompareError as e:
        return jsonify({"error": str(e)}), e.status_code

