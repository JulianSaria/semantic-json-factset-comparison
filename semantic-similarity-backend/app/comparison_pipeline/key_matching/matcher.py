from collections import defaultdict

from app.comparison_pipeline.key_matching.apply_strategy import apply_strategy
from app.comparison_pipeline.key_matching.strategies import exact_cost, normalized_cost, bert_cost
from app.model.MatchedKey import MatchedKey
from app.comparison_pipeline.key_matching.sbert_loader import get_sbert_model
from app.comparison_pipeline.transformations.format_local_missing import format_localMissing
from app.utils.create_anchor import create_anchor


def hierarchical_matching_for_secondary(primary_entities, secondary_entities,
                                        thresh_exact=0.0, thresh_norm=0.0, thresh_bert=0.4):
    """
    Perform hierarchical matching (exact, normalized, then BERT-based) between base Entities (from the base JSON)
    and Entities from one secondary JSON. For each secondary file, a base Entity gets at most one match.

    Returns: A dict mapping base Entity (from the base JSON) to a list of matched Entities from this secondary JSON.
    """
    local_primary = set(primary_entities)
    local_secondary = set(secondary_entities)
    stage_matches = {}  # Maps base Entity -> list of matched Entities

    # Inner helper function to run one matching stage.
    def run_stage(cost_func, threshold, model=None):
        nonlocal local_primary, local_secondary, stage_matches
        if not local_primary or not local_secondary:
            return
        primary_list = list(local_primary)
        secondary_list = list(local_secondary)
        matches = apply_strategy(cost_func, primary_list, secondary_list, model=model, threshold=threshold)
        for base, match in matches.items():
            stage_matches.setdefault(base, []).append(match)
            # Remove matched entities from further consideration.
            local_primary.discard(base)
            local_secondary.discard(match)

    # Stage 1: Exact Matching
    run_stage(exact_cost, thresh_exact, model=None)
    # Stage 2: Normalized Matching
    run_stage(normalized_cost, thresh_norm, model=None)
    # Stage 3: BERT-based Matching (if there are still unmatched keys)
    if local_primary and local_secondary:
        run_stage(bert_cost, thresh_bert, model=get_sbert_model())

    return stage_matches


def match_multiple_secondaries(base_entities, list_of_secondary_entities, detail,
                               thresh_exact=0.0, thresh_norm=0.0, thresh_bert=0.4):
    """
    Given a list of base Entities (from the base JSON) and a list where each element is a list of Entities
    from one secondary JSON, perform hierarchical matching for each secondary and aggregate the results.

    Returns: A dict mapping each base Entity to a MatchedKeys object that contains all matches from all secondaries.
    """
    # Initialize a global mapping: base Entity -> MatchedKeys instance.
    global_matches = {entity: MatchedKey(entity) for entity in base_entities}
    local_missing: dict[str, dict] = defaultdict(lambda: {"count": 0, "sources": set()})

    # Process each secondary JSON.
    for secondary_entities in list_of_secondary_entities:
        if secondary_entities[0].key != "dummy_no_key_placeholder":
            secondary_matches = hierarchical_matching_for_secondary(
                base_entities, secondary_entities,
                thresh_exact=thresh_exact,
                thresh_norm=thresh_norm,
                thresh_bert=thresh_bert
            )
        else:
            secondary_matches = {}
        source_url = secondary_entities[0].source if secondary_entities else "<unknown>"

        matched_sec = {m for matches in secondary_matches.values() for m in matches}

        for ent in secondary_entities:
            if ent not in matched_sec:
                if ent.key != "dummy_no_key_placeholder":
                    rec = local_missing[ent.key]
                    rec["count"] += 1
                    domain = create_anchor(source_url)
                    rec["sources"].add(domain)

        for base in base_entities:
            mk = global_matches[base]
            if base in secondary_matches:
                for match in secondary_matches[base]:
                    mk.add_match(match)
            else:
                mk.add_remote_missing(source_url)

    final_local_missing = {}
    for key, rec in local_missing.items():
        sources_list = list(rec.get("sources", []))

        formatted = format_localMissing(
            missing_srcs=sources_list,
            detail=detail,
            key=key
        )
        final_local_missing[key] = formatted

    return global_matches, dict(final_local_missing)
