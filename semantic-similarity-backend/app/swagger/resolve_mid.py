from flask import current_app
import requests

def _fetch_mid_from_google(name, typ, api_key):
    """
    Call Google KG Search API and return the MID ("/m/...") or None.
    """
    params = {
        "query": name,
        "limit": 1,
        "key": api_key,
    }
    if typ is not None:
        # Google expects schema.org-like types, e.g. Person, Organization, etc.
        params["types"] = typ

    resp = requests.get("https://kgsearch.googleapis.com/v1/entities:search", params=params, timeout=5)
    resp.raise_for_status()
    data = resp.json()
    items = data.get("itemListElement") or []
    if not items:
        return None

    result = items[0].get("result", {})
    kg_id = result.get("@id")  # e.g. "kg:/m/0dl567"
    if not kg_id:
        return None
    return kg_id


def get_mid_from_name_and_type(base_name, base_type, secondary_names, secondary_types, google_api_key):
    mids_found = set()
    mid = _fetch_mid_from_google(base_name, base_type, google_api_key)
    if mid:
        mids_found.add(mid)
    for index, name in enumerate(secondary_names):
        mid = _fetch_mid_from_google(name, secondary_types[index], google_api_key)
        if mid:
            mids_found.add(mid)
    return mids_found

