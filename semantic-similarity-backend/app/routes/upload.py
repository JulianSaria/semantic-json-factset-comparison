from flask import Blueprint, request, jsonify, session
from app.infrastructure.session_store import SessionStore
from app.services.upload_service import UploadService, UploadError

upload_bp = Blueprint('upload_bp', __name__)


@upload_bp.route('/upload', methods=['POST'])
def upload_files():
    """
    Upload base + secondary JSON files (multipart/form-data) and store them in the session.
    Clears any cached analysis to avoid stale results.
    """
    store = SessionStore(session)

    try:
        base_filename, base_json, secondary_filenames, secondary_jsons = UploadService.process(request.files)
        store.save_uploaded_files(base_filename, base_json, secondary_filenames, secondary_jsons)
        store.clear_analysis_cache()

    except UploadError as e:
        return jsonify({"error": e.message}), e.status_code

    return jsonify({"message": "Files uploaded successfully."}), 200
