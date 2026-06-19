def _extract_tokens_response(result) -> dict[str, int]:
    return {
        "input": getattr(getattr(result, "usage", None), "input_tokens", 0),
        "output": getattr(getattr(result, "usage", None), "output_tokens", 0),
        "reasoning": getattr(getattr(getattr(result, "usage", None), "output_tokens_details", {}), "reasoning_tokens", 0)
    }


def _extract_tokens_list_response(results: list) -> dict[str, int]:
    """
    Sum up prompt and completion tokens across all results.
    """
    total_input = sum(getattr(getattr(res, "usage", None), "input_tokens", 0)
                      for res in results)
    total_output = sum(getattr(getattr(res, "usage", None), "output_tokens", 0)
                       for res in results)
    total_reasoning = sum(
        getattr(getattr(getattr(res, "usage", None), "output_tokens_details", {}), "reasoning_tokens", 0) for res in results)
    return {"input": total_input, "output": total_output, "reasoning": total_reasoning}


def _extract_tokens_completions(result) -> dict[str, int]:
    return {
        "input": getattr(getattr(result, "usage", None), "prompt_tokens", 0),
        "output": getattr(getattr(result, "usage", None), "completion_tokens", 0),
        "reasoning":  getattr(getattr(getattr(result, "usage", None), "completion_tokens_details", None), "reasoning_tokens", 0)
    }


def _extract_tokens_list_completions(results: list) -> dict[str, int]:
    """
    Sum up prompt and completion tokens across all results.
    """
    total_input = sum(getattr(getattr(res, "usage", None), "prompt_tokens", 0)
                      for res in results)
    total_output = sum(getattr(getattr(res, "usage", None), "completion_tokens", 0)
                       for res in results)
    total_reasoning = sum(getattr(getattr(getattr(res, "usage", None), "completion_tokens_details", None), "reasoning_tokens", 0)
                          for res in results)
    return {"input": total_input, "output": total_output, "reasoning": total_reasoning}


def extract_tokens(result, API_endpoint) -> dict[str, int]:
    """
    Extract token usage from a single OpenAI SDK result.

    Parameters:
    result: SDK result object with a `.usage` attribute (Responses or Completions shape).
    API_endpoint (str): "responses" or "completions" (controls which usage fields are read).

    Returns:
    dict[str, int]: {"input": <int>, "output": <int>, "reasoning": <int>}.
    Missing fields default to 0.
    """
    if API_endpoint == "completions":
        return _extract_tokens_completions(result)
    elif API_endpoint == "responses":
        return _extract_tokens_response(result)
    else:
        return _extract_tokens_response(result)


def extract_tokens_list(result, API_endpoint) -> dict[str, int]:
    """
    Sum token usage across multiple OpenAI SDK results.
    Parameters:
    results (list): List of SDK result objects with a `.usage` attribute.
    API_endpoint (str): "responses" or "completions".

    Returns:
    dict[str, int]: {"input": <int>, "output": <int>, "reasoning": <int>}.
    Missing fields default to 0.
    """
    if API_endpoint == "completions":
        return _extract_tokens_list_completions(result)
    elif API_endpoint == "responses":
        return _extract_tokens_list_response(result)
    else:
        return _extract_tokens_list_response(result)
