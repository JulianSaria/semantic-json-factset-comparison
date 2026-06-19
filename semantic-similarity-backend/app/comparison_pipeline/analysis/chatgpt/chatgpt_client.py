from flask import current_app
from app.comparison_pipeline.analysis.chatgpt.functional.chatgpt_func import chatGPT_response_generation_func_async
from app.comparison_pipeline.analysis.chatgpt.textual.chatgpt_prompt_par import chatGPT_response_generation_async
from app.comparison_pipeline.analysis.chatgpt.textual.chatgpt_prompt_single import chatGPT_response_generation
import asyncio


class ChatGPTError(Exception):
    """Raised when a requested model/run_mode is unsupported or client selection fails."""
    pass


class ChatGPTClient:
    """
    Thin facade that routes generation requests to either OpenAI or Azure clients and to the chosen run mode.

    Responsibilities:
    - select the correct underlying SDK client (OpenAI vs Azure; sync vs async)
    - dispatch to the appropriate generation implementation (func / prompt_par / prompt_single)

    Notes:
    - `azure_models` and `openai_models` contain the allowed model/deployment identifiers.
    - `run_mode` controls whether async dispatch is used ("func", "prompt_par") or sync ("prompt_single").
    """

    def __init__(self, openai_sync, openai_async, azure_sync, azure_async, azure_models: list[str],
                 openai_models: list[str]):
        self.openai_sync = openai_sync
        self.openai_async = openai_async
        self.azure_sync = azure_sync
        self.azure_async = azure_async
        self.azure_models = set(azure_models)
        self.openai_models = set(openai_models)

    def generate(self, matched_keys: dict, domain: str, detail: str, model: str, reasoning_effort: str,
                 temperature: float, max_tokens: int, run_mode: str) -> tuple[dict, dict]:
        """
        Generate analysis for the given matched keys using the selected model and run mode.

        Parameters:
        matched_keys (dict): Mapping of base Entity -> MatchedKey.
        domain (str): Domain prompt selection (e.g., "movie").
        detail (str): Detail level (short/moderate/detailed/in_depth/swagger).
        model (str): Model name or Azure deployment name.
        reasoning_effort (str): Reasoning effort (if supported by model).
        temperature (float): Sampling temperature.
        max_tokens (int): Max output tokens for the request.
        run_mode (str): One of {"func", "prompt_par", "prompt_single"}.

        Returns:
        tuple:
          - analysis_map (dict): Mapping "<key><idx>" -> analysis payload (dict).
          - token_usage (dict[str, int]): {"input": int, "output": int, "reasoning": int}.
            Missing fields default to 0.

        Raises:
        ChatGPTError: For unknown model or unsupported run_mode.
        """
        async_mode = run_mode in ("func", "prompt_par")
        client = self._select_client(model, async_mode)
        api_family = current_app.config.get("OPENAI_API_FAMILY")
        result_map, result_tokens = self._generate_chatGPT_response(client, matched_keys, domain, detail, model,
                                                                    reasoning_effort, temperature, max_tokens, run_mode, api_family)

        return result_map, result_tokens

    def _select_client(self, model: str, async_mode: bool):
        """Return the appropriate SDK client instance for (model, async_mode); raise ChatGPTError if unknown model."""
        if model in self.azure_models:
            return self.azure_async if async_mode else self.azure_sync

        if model in self.openai_models:
            return self.openai_async if async_mode else self.openai_sync
        else:
            raise ChatGPTError(f"Model {model} is not available")

    def _generate_chatGPT_response(self, client, matched_keys, domain, detail, model,
                                   reasoning_effort, temperature, max_tokens, run_mode, api_family):
        if run_mode == "func":
            return self._run_async(
                chatGPT_response_generation_func_async(
                    client, matched_keys, domain, detail, model, reasoning_effort, temperature, max_tokens, api_family
                )
            )
        if run_mode == "prompt_par":
            return self._run_async(
                chatGPT_response_generation_async(
                    client, matched_keys, domain, detail, model, reasoning_effort, temperature, max_tokens, api_family
                )
            )
        if run_mode == "prompt_single":
            return chatGPT_response_generation(
                client, matched_keys, domain, detail, model, reasoning_effort, temperature, max_tokens, api_family
            )
        raise ChatGPTError(f"Invalid run_mode '{run_mode}' (expected 'func', 'prompt_par', 'prompt_single')")

    def _run_async(self, coro):
        """Minimal safety: fail clearly if already inside an event loop."""
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(coro)
        raise ChatGPTError("Async generation called from an active event loop; use an async API or refactor.")
