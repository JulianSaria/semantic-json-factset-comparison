from collections import defaultdict
import re


def strip_html_link(s):
    m = re.search(r'href="([^"]+)"', s)
    return m.group(1) if m else s


def transform_to_swagger_response(transformed, matched_keys, local_missing, secondary_entities, mid):

    base_url = next(iter(matched_keys.values())).base_entity.source
    # ----------------------------------------------------------
    # Step 1: build lookup of analysis from transformed
    # ----------------------------------------------------------
    analysis_map = defaultdict(lambda: {
        "matched": set(),  # set of URLs (for non-list logic)
        "semi": set(),
        "mismatched": set(),
        "remote": set(),
        "pm": "rule-based",
        # for list elements only: map of numeric source-id -> matched index in that source's list
        "matched_idx_by_src_link": {}
    })

    sec_lookup = {
        group[0].source: {e.key: e.value for e in group}
        for group in secondary_entities
    }

    for key, entry in transformed.items():
        if isinstance(entry, dict):
            analysis = entry.get("analysis", {})
            # These may be URLs; keep as URLs like before
            analysis_map[key]["matched"].update(
                strip_html_link(s) for s in analysis.get("matched", {}).get("sources", []))
            analysis_map[key]["semi"].update(
                strip_html_link(s) for s in analysis.get("semiMatched", {}).get("sources", []))
            analysis_map[key]["mismatched"].update(
                strip_html_link(s) for s in analysis.get("mismatched", {}).get("sources", []))
            analysis_map[key]["remote"].update(
                strip_html_link(s) for s in analysis.get("remoteMissing", {}).get("sources", []))
            analysis_map[key]["pm"] = analysis.get("pm", "rule-based")

            # NEW: keep numeric source-id → matched index mapping for this element
            m_srcs = analysis.get("matched", {}).get("sources", []) or []
            m_idxs = analysis.get("matched", {}).get("indices", []) or []
            # m_srcs are numeric ids (e.g., 1, 2, ...), m_idxs the aligned indices into that source's list
            matched_by_link = {}
            for i, s_link in enumerate(m_srcs):
                matched_by_link[s_link] = m_idxs[i]
            analysis_map[key]["matched_idx_by_src_link"] = matched_by_link

        elif isinstance(entry, list):
            # list of dicts, each has its own analysis
            for idx, sub in enumerate(entry):
                analysis = sub.get("analysis", {})
                sub_key = f"{key}{idx}"

                # Legacy URL sets (if provided as URLs)
                analysis_map[sub_key]["matched"].update(
                    strip_html_link(s) for s in analysis.get("matched", {}).get("sources", []))
                analysis_map[sub_key]["semi"].update(
                    strip_html_link(s) for s in analysis.get("semiMatched", {}).get("sources", []))
                analysis_map[sub_key]["mismatched"].update(
                    strip_html_link(s) for s in analysis.get("mismatched", {}).get("sources", []))
                analysis_map[sub_key]["remote"].update(
                    strip_html_link(s) for s in analysis.get("remoteMissing", {}).get("sources", []))
                analysis_map[sub_key]["pm"] = analysis.get("pm", "rule-based")

                # NEW: keep numeric source-id → matched index mapping for this element
                m_srcs = analysis.get("matched", {}).get("sources", []) or []
                m_idxs = analysis.get("matched", {}).get("indices", []) or []
                # m_srcs are numeric ids (e.g., 1, 2, ...), m_idxs the aligned indices into that source's list
                matched_by_link = {}
                for i, s_link in enumerate(m_srcs):
                    matched_by_link[strip_html_link(s_link)] = m_idxs[i]
                analysis_map[sub_key]["matched_idx_by_src_link"] = matched_by_link

    # ----------------------------------------------------------
    # Step 2: prepare output structure
    # ----------------------------------------------------------
    swagger_by_source = defaultdict(lambda: {
        "equals": {},
        "conflicting": {},
        "remoteMissing": {},
        "localMissing": {},
        "pm": {}
    })

    # ----------------------------------------------------------
    # Step 3: fill it from matched_keys using analysis_map
    # ----------------------------------------------------------
    for mk in matched_keys.values():
        base_val = mk.base_entity.value
        key_name = mk.base_entity.key

        # For this matched-key, build a 1-based index → URL map for sources,
        # so we can translate numeric ids (1,2,...) from analysis into URLs.
        src_index_map = {}  # 1-based index -> URL
        url_to_src_num = {}  # URL -> 1-based index
        for i, ent in enumerate(mk.matched_entities, start=1):
            src_index_map[i] = ent.source
            url_to_src_num[ent.source] = i

        data_type_base_val = "SIMPLE"
        if isinstance(base_val, list):
            src_list = list(base_val)
            data_type_base_val = "LIST"
        elif isinstance(base_val, dict):
            data_type_base_val = "DICT"

        for ent in mk.matched_entities:
            src = ent.source
            val = ent.value

            data_type_val = "SIMPLE"
            if isinstance(val, list):
                src_list = list(val)
                data_type_val = "LIST"
            elif isinstance(val, dict):
                data_type_val = "DICT"

            if isinstance(base_val, list):
                # Aggregate list behavior:
                # First object: base list + [0..n-1]
                base_list = list(base_val)
                first_indices = list(range(len(base_list)))
                first_obj = {"LIST": base_list, "indices": first_indices}

                # Second object: source list + indices aligned to base via matched_idx_by_src_num per element
                src_num = url_to_src_num.get(src, None)

                second_indices = []
                for idx in range(len(base_list)):
                    sub_key = f"{key_name}{idx}"
                    match_map = analysis_map[sub_key].get("matched_idx_by_src_link", {})
                    # default to -1 when no mapping found
                    second_indices.append(match_map.get(src, -1))

                if data_type_val == "LIST":
                    second_obj = {"LIST": src_list, "indices": second_indices}
                else:
                    second_indices = [-2 if x == -1 else x for x in second_indices]
                    second_obj = {data_type_val: val}

                # Decide equals vs conflicting at the list level for this source:
                # if every element matched (no -1), it's equals; otherwise conflicting.
                has_unmatched = any(i == -1 for i in second_indices) and len(second_indices)!=len(base_list)

                target_bucket = "conflicting" if has_unmatched else "equals"
                swagger_by_source[src][target_bucket][key_name] = [first_obj, second_obj]

                # PM at list-key granularity
                # Use pm from first element if present, else fallback
                pm_val = analysis_map.get(f"{key_name}0", {}).get("pm", analysis_map.get(key_name, {}).get("pm",
                                                                                                           "rule-based"))
                swagger_by_source[src]["pm"][key_name] = pm_val

            else:
                pm_val = analysis_map[key_name].get("pm", "rule-based")
                if src in analysis_map[key_name]["matched"]:
                    swagger_by_source[src]["equals"][key_name] = [{data_type_base_val: base_val}, {data_type_val: val}]
                elif (src in analysis_map[key_name]["semi"] or
                      src in analysis_map[key_name]["mismatched"]):
                    swagger_by_source[src]["conflicting"][key_name] = [{data_type_base_val: base_val},
                                                                       {data_type_val: val}]
                swagger_by_source[src]["pm"][key_name] = pm_val

        # explicit remote missing
        for src in mk.remote_missing_sources:
            swagger_by_source[strip_html_link(src)]["remoteMissing"][key_name] = base_val
    # ----------------------------------------------------------
    # Step 4: include local Missing
    # ----------------------------------------------------------
    for key_name, info in local_missing.items():
        for s in info.get("sources", []):
            src = strip_html_link(s)
            val = sec_lookup.get(src, {}).get(key_name, None)
            swagger_by_source[src]["localMissing"][key_name] = val

    # ----------------------------------------------------------
    # Step 5: return as a list grouped by source
    # ----------------------------------------------------------
    result = []
    for src, groups in swagger_by_source.items():
        result.append({
            "base_url": base_url,
            "conflicting": groups["conflicting"],
            "equals": groups["equals"],
            "exturl": src,
            "localMissing": groups["localMissing"],
            "mid": mid,
            "pm": groups["pm"],
            "remoteMissing": groups["remoteMissing"]
        })
    return result


def transform_to_swagger_response2(transformed, matched_keys, local_missing, secondary_entities):
    base_url = next(iter(matched_keys.values())).base_entity.source
    # ----------------------------------------------------------
    # Step 1: build lookup of analysis from transformed
    # ----------------------------------------------------------
    analysis_map = defaultdict(lambda: {
        "matched": set(),
        "semi": set(),
        "mismatched": set(),
        "remote": set()
    })

    sec_lookup = {
        group[0].source: {e.key: e.value for e in group}
        for group in secondary_entities
    }

    for key, entry in transformed.items():
        if isinstance(entry, dict):
            # single dict with analysis
            analysis = entry.get("analysis", {})
            analysis_map[key]["matched"].update(
                strip_html_link(s) for s in analysis.get("matched", {}).get("sources", []))
            analysis_map[key]["semi"].update(
                strip_html_link(s) for s in analysis.get("semiMatched", {}).get("sources", []))
            analysis_map[key]["mismatched"].update(
                strip_html_link(s) for s in analysis.get("mismatched", {}).get("sources", []))
            analysis_map[key]["remote"].update(
                strip_html_link(s) for s in analysis.get("remoteMissing", {}).get("sources", []))
            analysis_map[key]["pm"] = analysis.get("pm", "rule-based")

        elif isinstance(entry, list):
            # list of dicts, each has its own analysis
            for idx, sub in enumerate(entry):
                analysis = sub.get("analysis", {})
                sub_key = f"{key}{idx}"  # keep them distinct
                analysis_map[sub_key]["matched"].update(
                    strip_html_link(s) for s in analysis.get("matched", {}).get("sources", []))
                analysis_map[sub_key]["semi"].update(
                    strip_html_link(s) for s in analysis.get("semiMatched", {}).get("sources", []))
                analysis_map[sub_key]["mismatched"].update(
                    strip_html_link(s) for s in analysis.get("mismatched", {}).get("sources", []))
                analysis_map[sub_key]["remote"].update(
                    strip_html_link(s) for s in analysis.get("remoteMissing", {}).get("sources", []))
                analysis_map[sub_key]["pm"] = analysis.get("pm", "rule-based")

    # ----------------------------------------------------------
    # Step 2: prepare output structure
    # ----------------------------------------------------------
    swagger_by_source = defaultdict(lambda: {
        "equals": {},
        "conflicting": {},
        "remoteMissing": {},
        "localMissing": {},
        "pm": {}
    })

    # ----------------------------------------------------------
    # Step 3: fill it from matched_keys using analysis_map
    # ----------------------------------------------------------
    for mk in matched_keys.values():
        base_val = mk.base_entity.value
        key_name = mk.base_entity.key

        # go through each secondary entity
        for ent in mk.matched_entities:
            src = ent.source
            val = ent.value

            if isinstance(base_val, list):
                # we assume base_val is also list-like
                for idx, base_item in enumerate(base_val):
                    sub_key = f"{key_name}{idx}"
                    pm_val = analysis_map[sub_key].get("pm", "rule-based")
                    # use corresponding base value if present
                    if src in analysis_map[sub_key]["matched"]:
                        swagger_by_source[src]["equals"][sub_key] = [base_item, val]
                    elif src in analysis_map[sub_key]["semi"] or src in analysis_map[sub_key]["mismatched"]:
                        swagger_by_source[src]["conflicting"][sub_key] = [base_item, val]
                    swagger_by_source[src]["pm"][sub_key] = pm_val
            else:
                pm_val = analysis_map[key_name].get("pm", "rule-based")
                # decide category based on analysis_map
                if src in analysis_map[key_name]["matched"]:
                    swagger_by_source[src]["equals"][key_name] = [base_val, val]
                elif (src in analysis_map[key_name]["semi"] or
                      src in analysis_map[key_name]["mismatched"]):
                    swagger_by_source[src]["conflicting"][key_name] = [base_val, val]
                swagger_by_source[src]["pm"][key_name] = pm_val

        # also handle explicit remote missing sources listed in matched key
        for src in mk.remote_missing_sources:
            swagger_by_source[strip_html_link(src)]["remoteMissing"][key_name] = base_val

    # ----------------------------------------------------------
    # Step 4: include local Missing
    # ----------------------------------------------------------
    for key_name, info in local_missing.items():
        for s in info.get("sources", []):
            src = strip_html_link(s)

            # Get the value from the secondary entities
            val = sec_lookup.get(src, {}).get(key_name, None)
            swagger_by_source[src]["localMissing"][key_name] = val
    # ----------------------------------------------------------
    # Step 5: return as a list grouped by source
    # ----------------------------------------------------------
    result = []
    for src, groups in swagger_by_source.items():
        result.append({
            "base_url": base_url,
            "conflicting": groups["conflicting"],
            "equals": groups["equals"],
            "exturl": src,
            "localMissing": groups["localMissing"],
            "mid": "null",
            "pm": groups["pm"],
            "remoteMissing": groups["remoteMissing"]
        })

    return result
