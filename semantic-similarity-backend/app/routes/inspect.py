from flask import Blueprint, jsonify, session
from app.infrastructure.session_store import SessionStore, SessionStoreError

inspect_bp = Blueprint('inspect_bp', __name__)


@inspect_bp.route('/inspect', methods=['GET'])
def inspect_files():
    """
    This endpoint is intended for debugging/inspection. It loads the base JSON and
    all secondary JSONs previously uploaded in the current session and returns them
    verbatim.
    """
    store = SessionStore(session)

    try:
        base_filename, base_json, secondary_filenames, secondary_jsons = store.load_uploaded_files()

        return jsonify({
            "base_filename": base_filename,
            "base_json": base_json,
            "secondary_filenames": secondary_filenames,
            "secondary_jsons": secondary_jsons
        }), 200

    except SessionStoreError as e:
        return jsonify({"error": str(e)}), e.status_code

