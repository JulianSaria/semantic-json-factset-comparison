import json

class UploadError(Exception):
    """
    Exception raised by UploadService to represent client-facing upload/validation errors.
    """
    def __init__(self, message, status_code=400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class UploadService:
    @staticmethod
    def process(files):
        """
        Validate and parse uploaded base and secondary JSON files.

        Parameters:
        files: Flask `request.files` (a dict-like MultiDict of FileStorage objects).

        Returns:
        tuple: (base_filename (str), base_json (dict), secondary_filenames (list[str]), secondary_jsons (list[dict]))

        Raises:
        UploadError: If required files are missing, invalid, or cannot be parsed/validated.
        """
        # 1) presence
        if 'base_file' not in files or 'secondary_files' not in files:
            raise UploadError("Please upload both base and secondary files")

        base_file = files['base_file']
        secondaries = files.getlist('secondary_files')

        # 2) non‐empty filenames
        if base_file.filename == '':
            raise UploadError("No base file selected")
        if not secondaries or all(f.filename == '' for f in secondaries):
            raise UploadError("No secondary files selected")

        # 3) validate + parse base
        base_json = UploadService._load_and_validate(base_file, base_file.filename)

        # 4) validate + parse each secondary
        secondary_filenames = []
        secondary_jsons = []
        for sf in secondaries:
            if sf.filename:
                secondary_jsons.append(
                    UploadService._load_and_validate(sf, sf.filename)
                )
                secondary_filenames.append(sf.filename)

        if not secondary_jsons:
            raise UploadError("No valid secondary files provided")

        return base_file.filename, base_json, secondary_filenames, secondary_jsons

    @staticmethod
    def _load_and_validate(file_storage, label):
        """
        Validate and parse a single uploaded JSON file.

        Parameters:
        file_storage: Werkzeug FileStorage for the uploaded file.
        label (str): Human-readable label used for error messages (usually the filename).

        Returns:
        dict: Parsed JSON object.

        Raises:
        UploadError: If extension/content-type checks fail, JSON parsing fails, or required keys are missing.
        """
        # enforce .json extension
        if not file_storage.filename.lower().endswith('.json'):
            raise UploadError(f"{label} file must have a .json extension")

        # enforce JSON content-type
        if file_storage.content_type not in ('application/json', 'application/octet-stream'):
            raise UploadError(f"{label} file must be a valid JSON file")

        # parse
        try:
            raw = file_storage.read().decode('utf-8')
            data = json.loads(raw)
        except Exception as e:
            raise UploadError(f"Error reading {label} file: {e}")

        # validate structure
        if not isinstance(data, dict):
            raise UploadError(f"{label} must be a JSON object")

        # validate required key
        if "data" not in data:
            raise UploadError(f"{label} must contain a 'data' key", 422)
        if "source" not in data:
            raise UploadError(f"{label} must contain a 'source' key", 422)

        return data
