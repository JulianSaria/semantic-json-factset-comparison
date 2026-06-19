"""
Parallel textual prompting ("prompt_par") generator.
Sends one request per MatchedKey concurrently and merges parsed analysis results.
"""
from flask import current_app
from app.comparison_pipeline.analysis.chatgpt.textual.prompts.developer_messages import generate_developer_message_async
from app.comparison_pipeline.analysis.chatgpt.textual.prompts.user_messages import generate_user_message
from app.comparison_pipeline.metrics.extract_tokens import extract_tokens_list
from app.comparison_pipeline.transformations.text_to_map import text_to_map
from app.comparison_pipeline.transformations.replace_id_with_link import replace_id_with_link
from app.comparison_pipeline.transformations.format_trivial_results import format_trivial_results
from app.utils.log_prompts import log_prompts
import asyncio


def get_keynames(entity):
    """Return expected analysis_map keys for an entity (key1..keyN for lists, else [key1])."""
    keynames = []
    if isinstance(entity.value, list):
        all_keynames = []
        for index in range(1, len(entity.value) + 1):
            all_keynames.append(entity.key + str(index))
        keynames.append(all_keynames)
    else:
        keynames.append([entity.key + "1"])
    return keynames


def build_call_args(*, api_endpoint: str, developer_message: str, user_message: str, model: str, max_tokens: int,
                    temperature: float, reasoning_effort: str, is_reasoning_model: bool) -> dict:
    api_endpoint = (api_endpoint or "").lower()
    call_args: dict = {"model": model, "store": True}

    if api_endpoint == "completions":
        call_args["messages"] = [
            {"role": "developer", "content": developer_message},
            {"role": "user", "content": user_message},
        ]
        call_args["max_completion_tokens"] = max_tokens
        if is_reasoning_model:
            call_args["reasoning_effort"] = reasoning_effort
        else:
            call_args["temperature"] = temperature

    elif api_endpoint == "responses":
        call_args["instructions"] = developer_message
        call_args["input"] = user_message
        call_args["max_output_tokens"] = max_tokens
        if is_reasoning_model:
            call_args["reasoning"] = {"effort": reasoning_effort}
        else:
            call_args["temperature"] = temperature

    else:
        raise ValueError(f"Unknown API_endpoint '{api_endpoint}'")
    return call_args


def create_request(client, api_endpoint: str, call_args: dict):
    api_endpoint = (api_endpoint or "").lower()
    if api_endpoint == "completions":
        return client.chat.completions.create(**call_args)
    if api_endpoint == "responses":
        return client.responses.create(**call_args)
    raise ValueError(f"Unknown API_endpoint '{api_endpoint}'")


async def chatGPT_response_generation_async(client, matched_keys, domain, detail, model, reasoning_effort, temperature,
                                            max_tokens, api_endpoint):
    """
    Generate analysis for multiple matched keys using parallel textual prompting (async).

    Behavior:
    - Builds one prompt per non-trivial MatchedKey and submits all requests concurrently.
    - Parses each model response into an analysis mapping keyed as "<key><idx>" (idx is 1-based for list keys).
    - Rewrites source-id references into HTML anchors using the lookup table produced during prompt construction.
    - Aggregates token usage across all requests.
    - Keys with no matched entities are handled locally without any LLM call.

    Parameters:
    client: OpenAI/Azure SDK client instance (must expose `.responses.create` or `.chat.completions.create`).
    matched_keys (dict): Mapping of base Entity -> MatchedKey.
    domain (str): Domain prompt selection (e.g., "movie").
    detail (str): Detail level (short/moderate/detailed/in_depth/swagger).
    model (str): Model name or Azure deployment name.
    reasoning_effort (str): Reasoning effort for reasoning-capable models (API-specific mapping).
    temperature (float): Temperature for non-reasoning models.
    max_tokens (int): Max output tokens.
    API_endpoint (str): "responses" or "completions".

    Returns:
    tuple:
     - result_map (dict): Merged mapping "<key><idx>" -> analysis payload.
     - result_tokens (dict[str, int]): {"input": int, "output": int, "reasoning": int}.
    """
    coros = []
    matched_keys_obj = list(matched_keys.values())
    lookup_tables = []
    expected_keynames = []
    trivial_results = {}
    for matched_obj in matched_keys_obj:
        if not matched_obj.matched_entities:
            trivial_results.update(format_trivial_results(detail, matched_obj, model))
        else:
            developer_message = generate_developer_message_async(domain, matched_obj.base_type,
                                                                 matched_obj.matched_types, detail)
            expected_keynames.extend(get_keynames(matched_obj.base_entity))
            user_message, lookup_table = generate_user_message(matched_obj, detail)
            lookup_tables.append(lookup_table)

            if current_app.config.get("LOG_PROMPTS"):
                log_prompts(matched_obj, "prompt_par", developer_message, user_message)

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

            coro = create_request(client, api_endpoint, call_args)
            coros.append(coro)

    results = await asyncio.gather(*coros) if coros else []
    result_map = {}
    for resp, lt, keynames in zip(results, lookup_tables, expected_keynames):
        mapped_response = text_to_map(resp, keynames, api_endpoint)
        mapped_response_links = replace_id_with_link(lt, mapped_response, model)
        result_map.update(mapped_response_links)
    result_tokens = extract_tokens_list(results, api_endpoint)
    result_map.update(trivial_results)
    return result_map, result_tokens
