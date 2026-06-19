class SessionStoreError(Exception):
    """
    Exception raised by the SessionStore to signal
    client‐facing errors with a specific HTTP status code.
    """
    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code

    def __str__(self):
        return self.message


class SessionStore:
    """
    Thin wrapper around the Flask session object for storing uploaded JSON files and cached results.

    Parameters:
    flask_session: The Flask `session` proxy (or a dict-like session object) for the current request.

    Notes:
    - This class stores uploaded file metadata/content in the session:
      - base_filename, base_json
      - secondary_filenames, secondary_jsons
    - It also implements a small cache for comparison results:
      - analysis (transformed result)
      - analysis_config (config snapshot)
      - analysis_metrics (metrics output)
    """
    def __init__(self, flask_session):
        self._s = flask_session

    def save_uploaded_files(self, base_filename, base_json, secondary_filenames, secondary_jsons):
        self._s['base_filename'] = base_filename
        self._s['base_json'] = base_json
        self._s['secondary_filenames'] = secondary_filenames
        self._s['secondary_jsons'] = secondary_jsons

    def load_uploaded_files(self):
        base_filename = self._s.get("base_filename")
        base = self._s.get("base_json")
        secondary_filenames = self._s.get("secondary_filenames")
        secondaries = self._s.get("secondary_jsons")
        if not base_filename or not base or not secondary_filenames or not secondaries:
            raise SessionStoreError("No files to inspect or compare. Please upload files first.", 400)
        return base_filename, base, secondary_filenames, secondaries

    def clear_analysis_cache(self):
        for key in ('analysis', 'analysis_config', 'analysis_metrics'):
            self._s.pop(key, None)

    def get_analysis_if_matching(self, config):
        if self._s.get('analysis') and self._s.get('analysis_config') == config.__dict__:
            return {"transformed": self._s['analysis'], "metrics": self._s.get('analysis_metrics')}
        return None

    def save_analysis(self, result, config, metrics):
        self._s['analysis'] = result
        self._s['analysis_config'] = config.__dict__
        self._s['analysis_metrics'] = metrics
