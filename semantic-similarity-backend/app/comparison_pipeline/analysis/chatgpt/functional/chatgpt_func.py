"""
Functional prompting ("func") generator.
Sends one function-calling request per non-trivial MatchedKey and merges the parsed tool arguments
into a single analysis mapping. Also performs token-based TPM throttling (best-effort).
"""
from flask import current_app
from app.comparison_pipeline.analysis.chatgpt.functional.prompts.developer_messages import \
    generate_developer_message_async
from app.comparison_pipeline.analysis.chatgpt.functional.prompts.user_messages import generate_user_message_async
from app.comparison_pipeline.analysis.chatgpt.functional.prompts.functions import generate_function, \
    generate_tool_choice
from app.comparison_pipeline.metrics.extract_tokens import extract_tokens_list
from app.comparison_pipeline.transformations.function_to_map import function_to_map
from app.comparison_pipeline.transformations.replace_id_with_link import replace_id_with_link_all
from app.comparison_pipeline.transformations.format_trivial_results import format_trivial_results
from app.utils.log_prompts import log_prompts
import asyncio
import time
import tiktoken
import json

TPM_LIMIT = 50000
WINDOW = 60  # seconds
used_tokens = 0
buffer = 300
window_start = time.time()


def get_tokenizer_for_model(model_name: str):
    try:
        return tiktoken.encoding_for_model(model_name)
    except KeyError:
        # fallback to cl100k_base for unknown models
        return tiktoken.get_encoding("cl100k_base")


def encode_text(text: str, enc) -> int:
    return len(enc.encode(text or ""))


def encode_dictionaries(content, enc):
    total = 0
    if isinstance(content, dict) and "function" in content:
        fn = content.get("function", {})
        total += encode_text(content.get("type", ""), enc)
        for param in fn.values():
            total += encode_text(json.dumps(param, ensure_ascii=False), enc)
        return total

    if isinstance(content, dict):
        for param in content.values():
            total += encode_text(json.dumps(param, ensure_ascii=False), enc)
        return total
    return 0


def count_tokens(model: str, content) -> int:
    """Count tokens for strings or list-of-role-messages."""
    enc = get_tokenizer_for_model(model)

    total = 0

    if isinstance(content, str):
        return encode_text(content, enc)

    if isinstance(content, list):
        for m in content:
            if "content" in m:
                total += encode_text(m.get("content", ""), enc)
            else:
                for func in content:
                    total += encode_dictionaries(func, enc)
        return total
    return 0


async def safe_request(coro, estimated_input_tokens, max_tokens, lock):
    """Handles TPM limiting."""
    global used_tokens, window_start, buffer

    async with lock:
        now = time.time()
        if now - window_start > WINDOW:
            used_tokens = 0
            window_start = now
        if used_tokens + estimated_input_tokens + min(max_tokens, 10000) > TPM_LIMIT:
            sleep_time = WINDOW - (now - window_start)

            if sleep_time > 0:
                current_app.logger.info(f"Sleeping {sleep_time:.1f}s to respect TPM")
                await asyncio.sleep(sleep_time)
            used_tokens = 0
            window_start = time.time()

        used_tokens += estimated_input_tokens + buffer

    response = await coro

    if hasattr(response, "usage"):
        total_toks = getattr(response.usage, "total_tokens", 0)
        used_tokens -= estimated_input_tokens
        used_tokens += total_toks
    return response


def build_call_args_func(*, api_endpoint: str, developer_message: str, user_message: str, model: str, max_tokens: int,
                         temperature: float, reasoning_effort: str, is_reasoning_model: bool, tools,
                         tool_choice) -> dict:
    api_endpoint = (api_endpoint or "").lower()

    call_args: dict = {
        "model": model,
        "store": True,
        "tools": tools,
        "tool_choice": tool_choice,
    }

    if api_endpoint == "completions":
        call_args["messages"] = [
            {"role": "system", "content": developer_message},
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
        raise ValueError(f"Unknown api_endpoint '{api_endpoint}'")

    return call_args


async def chatGPT_response_generation_func_async(client, matched_keys, domain, detail, model, reasoning_effort,
                                                 temperature, max_tokens, api_endpoint):
    """
    Generate analysis via function calling for multiple matched keys (async).

    Behavior:
    - Builds one tool-calling request per non-trivial MatchedKey and submits all requests concurrently.
    - Applies best-effort TPM throttling based on an estimated input token count when submitting requests.
    - Extracts tool-call arguments and converts them into an analysis mapping keyed as "<key><idx>".
    - Rewrites source-id references into HTML anchors using the lookup table produced during prompt construction.
    - Aggregates token usage across all requests.
    - Keys with no matched entities are handled locally without any LLM call.

    Parameters:
    client: OpenAI/Azure SDK client (must expose `.responses.create` or `.chat.completions.create`).
    matched_keys (dict): Mapping base Entity -> MatchedKey.
    domain (str): Domain prompt selection (e.g., "movie").
    detail (str): Output detail level (short/moderate/detailed/in_depth/swagger).
    model (str): Model name or Azure deployment name.
    reasoning_effort (str): Reasoning effort for reasoning-capable models (API-dependent field).
    temperature (float): Sampling temperature for non-reasoning models.
    max_tokens (int): Output token budget per request.
    api_endpoint (str): "responses" or "completions".

    Returns:
    tuple:
      - analysis_map (dict): Merged mapping "<key><idx>" -> analysis payload.
      - token_usage (dict[str, int]): {"input": int, "output": int, "reasoning": int}.
    """
    lock = asyncio.Lock()
    coros = []
    matched_keys_obj = list(matched_keys.values())
    lookup_tables = []
    trivial_results = {}
    nontrivial_matched_keys = []
    for matched_obj in matched_keys_obj:
        if not matched_obj.matched_entities:
            trivial_results.update(format_trivial_results(detail, matched_obj, model))
        else:
            developer_message = generate_developer_message_async(
                domain, matched_obj.base_type, matched_obj.matched_types, detail
            )

            user_message, lookup_table = generate_user_message_async(matched_obj, detail)
            lookup_tables.append(lookup_table)

            if current_app.config.get("LOG_PROMPTS"):
                log_prompts(matched_obj, "prompt_par", developer_message, user_message)

            is_reasoning_model = model in current_app.config.get("REASONING_MODELS", [])

            tools = generate_function(detail, matched_obj.base_type, api_endpoint)
            tool_choice = generate_tool_choice(api_endpoint)

            call_args = build_call_args_func(
                api_endpoint=api_endpoint,
                developer_message=developer_message,
                user_message=user_message,
                model=model,
                max_tokens=max_tokens,
                temperature=temperature,
                reasoning_effort=reasoning_effort,
                is_reasoning_model=is_reasoning_model,
                tools=tools,
                tool_choice=tool_choice,
            )

            if api_endpoint == "completions":
                estimated_in = (
                        count_tokens(model, call_args["messages"]) +
                        count_tokens(model, call_args["tools"])

                )
                coro = client.chat.completions.create(**call_args)
            elif api_endpoint == "responses":
                estimated_in = (
                        count_tokens(model, call_args.get("instructions", "")) +
                        count_tokens(model, call_args["input"]) +
                        count_tokens(model, call_args["tools"])
                )
                coro = client.responses.create(**call_args)

            nontrivial_matched_keys.append(matched_obj)
            coros.append(safe_request(coro, estimated_in, max_tokens, lock))

    result = await asyncio.gather(*coros) if coros else []

    result_map = function_to_map(result, nontrivial_matched_keys, api_endpoint)
    result_map = replace_id_with_link_all(lookup_tables, result_map, model)
    result_tokens = extract_tokens_list(result, api_endpoint)
    result_map.update(trivial_results)
    return result_map, result_tokens
