import numbers
from app.comparison_pipeline.transformations.format_remote_missing import format_remoteMissing


def transform_to_json_response(matched, analysis_map, detail):
    """
    Build the API response JSON by attaching analysis results to each matched base key.

    For each `MatchedKey` in `matched`, the base value is emitted in a type-dependent shape:
    - scalar (str/number): { "<key>": { "<key>": <value>, "analysis": {...} } }
    - dict:               { "<key>": { ...<dict fields>..., "analysis": {...} } }
    - list:               { "<key>": [ { ...elem..., "analysis": {...} }, ... ] }

    Analysis is looked up in `analysis_map` using keys of the form f"{key}{idx}" (1-based index
    for list elements). `remoteMissing` is always added to the analysis via `format_remoteMissing`.
    """
    response_json = {}
    for matched_obj in matched.values():
        key = matched_obj.base_entity.key
        value = matched_obj.base_entity.value

        # Helper: fetch per-index analysis and always inject remoteMissing.
        def get_analysis(idx: int = 1):
            raw = analysis_map.get(f"{key}{idx}", "No analysis available")

            # Normalize to a dict so downstream always sees a uniform shape.
            if isinstance(raw, dict):
                analysis = raw.copy()
            else:  # str, int, None, …
                analysis = {"error": raw}  # wrap it
            # Add remote-missing info
            rm = format_remoteMissing(
                list(matched_obj.remote_missing_sources),
                detail,
                key
            )
            analysis["remoteMissing"] = rm
            return analysis

        # Scalar
        if isinstance(value, (str, numbers.Number)):
            response_json[key] = {key: value, "analysis": get_analysis()}

        # Dict
        elif isinstance(value, dict):
            out = {**value, "analysis": get_analysis()}
            response_json[key] = out

        # List
        elif isinstance(value, list):
            out_list = []
            if value:
                first_analysis = get_analysis(1)  # may be "error" or normal dict
                for i, element in enumerate(value, start=1):
                    # If per-element analysis is missing, reuse the first element's analysis.
                    if f"{key}{i}" in analysis_map:
                        analysis_json = get_analysis(i)
                    else:
                        analysis_json = first_analysis

                    if isinstance(element, dict):
                        new_elem = {**element, "analysis": analysis_json}
                    else:
                        new_elem = {key: element, "analysis": analysis_json}
                    out_list.append(new_elem)
            else:
                # Empty list: synthesize a single entry carrying the list + analysis.
                if f"{key}1" in analysis_map:
                    analysis_json = get_analysis(1)
                else:
                    analysis_json = {"error": "No analysis available"}
                # nothing to merge with, just keep analysis as a single object
                out_list.append({key: value, "analysis": analysis_json})
            response_json[key] = out_list

        # Fallback
        else:
            response_json[key] = {key: value, "analysis": get_analysis()}
    return response_json
