from app.utils.create_anchor import create_anchor
import re


def _include_links_in_text(text, lookup_table):
    """Replace 'Source(s) <id>' patterns in free text with HTML anchors using `lookup_table`."""

    def replace_source_ids(match):
        matched = match.group(0)
        # If the first letter is uppercase, return capitalized 'Sources'
        if matched[0].isupper():
            return 'Sources'
        return 'sources'

    def replace_source_id(match):
        matched = match.group(0)
        # If the first letter is uppercase, return capitalized 'Source'
        if matched[0].isupper():
            return 'Source'
        return 'source'

    text = re.sub(r'\bsource_ids\b', replace_source_ids, text, flags=re.IGNORECASE)
    text = re.sub(r'\bsource_id\b', replace_source_id, text, flags=re.IGNORECASE)

    def list_replacer(match):
        prefix = match.group(1)
        open_paren = match.group(2)
        list_part = match.group(3)
        close_paren = match.group(4)

        # Inner replacer for individual numbers in the list
        def num_replacer(num_match):
            num_str = num_match.group(0)
            num = int(num_str)
            if num in lookup_table:
                return create_anchor(lookup_table[num])
            return num_str

        # Replace only the digits in the list_part
        replaced_list = re.sub(r'\b\d+\b', num_replacer, list_part)
        return prefix + open_paren + replaced_list + close_paren

    # Matches:
    # - Numbers after "source(s)" (e.g., "Source 4 is matched")
    # - Numbers in lists after "source(s)" (e.g., "Sources 1, 2, and 4 are matched" or "Sources 1, 2, 4 are matched.")
    # - Number in lists with parenthesis after "source(s)" (e.g., "Sources (1, 2 and 4) are matched.)
    # Excludes:
    # - Numbers followed by " sources" (e.g., "X was matched in 4 sources")
    pattern = r'\b([Ss]ource[s]?\s+)(\(?)(\d+(?:\s*,\s*\d+)*\s*(?:(?:,\s*)?and\s+\d+)?)(\)?)\b(?!\s*[sS]ources)'

    result = re.sub(pattern, list_replacer, text)

    return result


def replace_id_with_link(lookup_table, response, model):
    """In-place: replace source ids in a single response mapping with HTML anchors; set `pm` to `model`."""
    for key, value in response.items():
        for section in ["matched", "semiMatched", "mismatched"]:
            if section in value:
                original_section = value[section]
                linked_sources = []
                linked_explanations = []

                if isinstance(original_section, int):
                    continue
                else:
                    for source in  original_section.get("sources", []):
                        if isinstance(source, dict):
                            id_ = source.get("source", "")
                            explanation = source.get("explanation", "")
                            explanation_linked = _include_links_in_text(explanation, lookup_table)
                            linked_explanations.append(explanation_linked)
                        else:
                            id_ = source

                        url = lookup_table[id_]
                        anchor = create_anchor(url)
                        linked_sources.append(anchor)

                summary = original_section.get("summary", "")
                linked_summary = _include_links_in_text(summary, lookup_table)

                if linked_explanations:
                    combined = [
                        {"source": s, "explanation": e}
                        for s, e in zip(linked_sources, linked_explanations)
                    ]
                    response[key][section] = {
                        "count": len(combined),
                        "sources": combined,
                        "summary": linked_summary
                    }
                elif linked_summary:
                    response[key][section] = {
                        "count": len(linked_sources),
                        "sources": linked_sources,
                        "summary": linked_summary
                    }
                else:
                    response[key][section] = {
                        "count": len(linked_sources),
                        "sources": linked_sources,
                    }
                    if section == "matched" and "indices" in original_section:
                        response[key][section]["indices"] = original_section["indices"]
        if "justification" in value:
            justification = value.get("justification", "")
            linked_justification = _include_links_in_text(justification, lookup_table)
            response[key]["justification"] = linked_justification
        response[key]["pm"] = model

    return response


def replace_id_with_link_all(lookup_tables, responses, model):
    """Apply `replace_id_with_link` across grouped responses using multiple lookup tables (based on key suffix
    index). """
    result = {}
    lt_index = 0
    last_num = None

    # relies on insertion order of `responses`
    for key, value in responses.items():
        # extract trailing number; default to 1 if absent
        m = re.search(r'(\d+)$', key)
        num = int(m.group(1)) if m else 1

        # when the index resets to 1 (and it's not the very first item), move to next lookup table
        if num == 1 and last_num is not None:
            lt_index += 1

        lt = lookup_tables[lt_index] if lt_index < len(lookup_tables) else {}

        # IMPORTANT: pass a single-entry dict because replace_id_with_link expects dict.items()
        patched = replace_id_with_link(lt, {key: value}, model)

        # merge back
        result.update(patched)
        last_num = num
    return result




