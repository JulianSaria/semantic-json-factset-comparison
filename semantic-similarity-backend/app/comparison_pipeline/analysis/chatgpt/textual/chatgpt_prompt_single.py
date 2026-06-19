"""
Single-shot textual prompting ("prompt_single") generator.
Concatenates all MatchedKeys into one prompt and sends a single LLM request.
"""
from flask import current_app
from app.comparison_pipeline.analysis.chatgpt.textual.prompts.developer_messages import generate_developer_message_sync
from app.comparison_pipeline.analysis.chatgpt.textual.prompts.user_messages import generate_user_message, add_complete_all_tasks_instruction
from app.comparison_pipeline.metrics.extract_tokens import extract_tokens
from app.comparison_pipeline.transformations.text_to_map import text_to_map
from app.comparison_pipeline.transformations.replace_id_with_link import replace_id_with_link_all
from app.comparison_pipeline.transformations.format_trivial_results import format_trivial_results
from app.comparison_pipeline.analysis.chatgpt.textual.chatgpt_prompt_par import get_keynames, build_call_args, create_request
from app.utils.log_prompts import log_prompts


def chatGPT_response_generation(client, matched_keys, domain, detail, model, reasoning_effort, temperature, max_tokens,
                                api_endpoint):
    """
    Generate analysis for multiple matched keys using parallel textual prompting (async).

    Behavior:
    - Builds one prompt per non-trivial MatchedKey and submits all requests concurrently.
    - Parses each model response into an analysis mapping keyed as "<key><idx>" (idx is 1-based for list keys).
    - Rewrites source-id references into HTML anchors using the lookup table produced during prompt construction.
    - Aggregates token usage across all requests.
    - Keys with no matched entities are handled locally without any LLM call.

    Parameters:
    client: OpenAI/Azure SDK client (Responses or Chat Completions compatible).
    matched_keys (dict): Mapping of base Entity -> MatchedKey.
    domain (str): Domain prompt selection (e.g., "movie").
    detail (str): Detail level (short/moderate/detailed/in_depth/swagger).
    model (str): Model name or Azure deployment name.
    reasoning_effort (str): Reasoning effort for reasoning-capable models.
    temperature (float): Temperature for non-reasoning models.
    max_tokens (int): Max output tokens.
    API_endpoint (str): "responses" or "completions".

    Returns:
    tuple:
     - analysis_map (dict): Merged mapping "<key><idx>" -> analysis payload.
     - token_usage (dict[str, int]): {"input": int, "output": int, "reasoning": int}.
    """
    base_value_types = set()
    matched_value_types = set()
    user_message = ""
    matched_keys_obj = list(matched_keys.values())
    lookup_tables = []
    expected_keynames = []
    trivial_results = {}
    non_trivial = False
    result = {}
    result_map = {}
    reduce = 0
    for index, matched_obj in enumerate(matched_keys_obj, start=1):
        if not matched_obj.matched_entities:
            trivial_results.update(format_trivial_results(detail, matched_obj, model))
            reduce += 1
        else:
            non_trivial = True
            prompt, lookup_table = generate_user_message(matched_obj, detail, index-reduce, True)
            user_message += prompt
            lookup_tables.append(lookup_table)
            expected_keynames.extend(get_keynames(matched_obj.base_entity))
            user_message += "\n-----\n"
            base_value_types.add(matched_obj.base_type)
            matched_value_types.update(matched_obj.matched_types)
    if non_trivial:
        user_message = add_complete_all_tasks_instruction(user_message, matched_keys_obj, reduce)

        developer_message = generate_developer_message_sync(domain, base_value_types, matched_value_types, detail)

        if current_app.config.get("LOG_PROMPTS"):
            log_prompts(matched_obj, "prompt_single", developer_message, user_message)

        is_reasoning_model = model in current_app.config.get("REASONING_MODELS", [])

        call_args = build_call_args(
            api_endpoint=api_endpoint,
            developer_message=developer_message,
            user_message=user_message,
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            reasoning_effort=reasoning_effort,
            is_reasoning_model=is_reasoning_model,
        )

        result = create_request(client, api_endpoint, call_args)

    if result:
        result_map = text_to_map(result, expected_keynames, api_endpoint)
        result_map = replace_id_with_link_all(lookup_tables, result_map, model)
    result_tokens = extract_tokens(result, api_endpoint)
    result_map.update(trivial_results)
    return result_map, result_tokens
