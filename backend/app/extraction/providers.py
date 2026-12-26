"""Provider-specific LLM adapters for TreatyLedger extraction.

This module implements :class:`LLMProvider` adapters for multiple LLM
providers and a factory (:func:`create_llm_provider`) that selects one
based on the ``LLM_PROVIDER`` environment variable.

Provider selection
------------------
The ``LLM_PROVIDER`` environment variable selects the provider:

- ``openai`` — OpenAI chat completions (default when unset)
- ``anthropic`` — Anthropic Messages API
- ``gemini`` — Google Gemini Generative Language API
- ``kilo`` — Kilo Code Gateway (OpenAI-compatible chat completions)

The factory is opt-in. :class:`LLMClient` continues to construct the
existing :class:`HttpLLMProvider` by default, so unsetting ``LLM_PROVIDER``
leaves the default client behavior unchanged.

API keys are read from environment variables only and are never hardcoded
or included in exception messages:

- ``OPENAI_API_KEY`` — OpenAI (``Authorization: Bearer``)
- ``ANTHROPIC_API_KEY`` — Anthropic (``x-api-key``)
- ``GEMINI_API_KEY`` — Google Gemini (``Authorization: Bearer``)
- ``KILO_API_KEY`` — Kilo Code Gateway (``Authorization: Bearer``)

Each provider is a thin adapter: it translates :meth:`complete` into its
provider's API and returns raw assistant text. Retry, validation, and
idempotency are owned by :class:`LLMClient`, so providers remain
interchangeable and the retry policy is consistent across providers.
"""

from __future__ import annotations

import os

import httpx

from .client import (
    LLMProvider,
    LLMProviderError,
    LLMTimeoutError,
)

__all__ = [
    "AnthropicProvider",
    "GeminiProvider",
    "KiloCodeGatewayProvider",
    "LLMProvider",
    "OpenAIProvider",
    "create_llm_provider",
]

# Status codes the client treats as transient and worth retrying.
_RETRYABLE_STATUS_CODES = frozenset({429, 500, 502, 503, 504})


def _map_http_error(exc: httpx.HTTPStatusError) -> LLMProviderError:
    """Map an httpx HTTP status error to a typed provider error.

    The status code is preserved so :class:`LLMClient` can decide whether
    the failure is transient (429/5xx) or permanent (other 4xx).
    """
    status_code = exc.response.status_code
    return LLMProviderError(
        f"LLM provider returned HTTP {status_code}",
        status_code=status_code,
    )


def _extract_openai_content(data: dict[str, object]) -> str:
    """Extract assistant text from an OpenAI-compatible chat response.

    Handles ``choices[0].message.content`` and a few common fallbacks.
    """
    choices = data.get("choices")
    if isinstance(choices, list) and choices:
        first = choices[0]
        if isinstance(first, dict):
            message = first.get("message")
            if isinstance(message, dict):
                content = message.get("content")
                if isinstance(content, str):
                    return content
    for key in ("content", "text", "output"):
        value = data.get(key)
        if isinstance(value, str):
            return value
    raise LLMProviderError("No text content found in LLM provider response.")


class _BaseProvider(LLMProvider):
    """Shared transport and error handling for provider adapters.

    Each concrete provider owns its URL, auth header shape, request payload
    and response parsing. This base only owns the httpx client, the per-call
    timeout, and the mapping of transport errors into typed LLM errors.
    """

    def __init__(self, *, timeout: float = 60.0) -> None:
        self._timeout = timeout
        self._client = httpx.AsyncClient(timeout=timeout)

    @property
    def client(self) -> httpx.AsyncClient:
        """Expose the transport client (useful for testing and teardown)."""
        return self._client

    async def aclose(self) -> None:
        await self._client.aclose()

    async def _post(
        self,
        url: str,
        *,
        headers: dict[str, str],
        payload: dict[str, object],
        timeout: float | None = None,
    ) -> httpx.Response:
        """POST JSON and return the response, translating transport errors."""
        try:
            return await self._client.post(
                url, json=payload, headers=headers, timeout=timeout
            )
        except httpx.TimeoutException as exc:
            effective = timeout if timeout is not None else self._timeout
            raise LLMTimeoutError(
                f"LLM provider request timed out after {effective}s"
            ) from exc
        except httpx.RequestError as exc:
            # Network-level failure: no status code, retried by the client.
            raise LLMProviderError(
                f"LLM provider request failed: {exc}"
            ) from exc


class OpenAIProvider(_BaseProvider):
    """OpenAI chat completions provider.

    Calls the standard OpenAI ``/chat/completions`` endpoint.
    Auth: ``Authorization: Bearer <OPENAI_API_KEY>``.
    """

    DEFAULT_BASE_URL = "https://api.openai.com"
    DEFAULT_MODEL = "gpt-4o"

    def __init__(
        self,
        *,
        api_key: str | None = None,
        model: str = DEFAULT_MODEL,
        base_url: str | None = None,
        timeout: float = 60.0,
    ) -> None:
        super().__init__(timeout=timeout)
        self._api_key = api_key or os.getenv("OPENAI_API_KEY")
        self._base_url = (
            base_url or os.getenv("OPENAI_BASE_URL") or self.DEFAULT_BASE_URL
        ).rstrip("/")
        self._model = model or os.getenv("OPENAI_MODEL", self.DEFAULT_MODEL)

    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        request_id: str | None = None,
        timeout: float | None = None,
    ) -> str:
        url = f"{self._base_url}/chat/completions"

        headers: dict[str, str] = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        if request_id:
            headers["Idempotency-Key"] = request_id

        payload: dict[str, object] = {
            "model": self._model,
            "messages": messages,
            "stream": False,
        }

        response = await self._post(
            url, headers=headers, payload=payload, timeout=timeout
        )

        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise _map_http_error(exc) from exc

        try:
            data = response.json()
        except ValueError as exc:
            raise LLMProviderError(
                "LLM provider returned a non-JSON response."
            ) from exc

        content = _extract_openai_content(data)
        if not content:
            raise LLMProviderError("LLM provider returned empty response content.")
        return content


class AnthropicProvider(_BaseProvider):
    """Anthropic Messages API provider.

    Endpoint: ``https://api.anthropic.com/v1/messages``.
    Auth: ``x-api-key: <ANTHROPIC_API_KEY>`` plus ``anthropic-version``.
    Text is extracted from the response ``content`` array (blocks of type
    ``"text"``). The ``system`` role is separated from conversation messages
    because Anthropic takes it as a top-level field.
    """

    BASE_URL = "https://api.anthropic.com"
    API_VERSION = "2023-06-01"
    DEFAULT_MODEL = "claude-3-5-sonnet-20241022"

    def __init__(
        self,
        *,
        api_key: str | None = None,
        model: str = DEFAULT_MODEL,
        base_url: str | None = None,
        timeout: float = 60.0,
        max_tokens: int = 1024,
    ) -> None:
        super().__init__(timeout=timeout)
        self._api_key = api_key or os.getenv("ANTHROPIC_API_KEY")
        self._base_url = (base_url or self.BASE_URL).rstrip("/")
        self._model = model or os.getenv("ANTHROPIC_MODEL", self.DEFAULT_MODEL)
        self._max_tokens = max_tokens

    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        request_id: str | None = None,
        timeout: float | None = None,
    ) -> str:
        url = f"{self._base_url}/v1/messages"

        system_messages = [m for m in messages if m.get("role") == "system"]
        chat_messages = [m for m in messages if m.get("role") != "system"]

        headers: dict[str, str] = {
            "Content-Type": "application/json",
            "anthropic-version": self.API_VERSION,
        }
        if self._api_key:
            headers["x-api-key"] = self._api_key
        if request_id:
            headers["anthropic-request-id"] = request_id

        payload: dict[str, object] = {
            "model": self._model,
            "max_tokens": self._max_tokens,
            "messages": [
                {
                    "role": m.get("role", "user"),
                    "content": m.get("content", ""),
                }
                for m in chat_messages
            ],
        }
        if system_messages:
            payload["system"] = system_messages[-1].get("content", "")

        response = await self._post(
            url, headers=headers, payload=payload, timeout=timeout
        )

        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise _map_http_error(exc) from exc

        try:
            data = response.json()
        except ValueError as exc:
            raise LLMProviderError(
                "LLM provider returned a non-JSON response."
            ) from exc

        content_blocks = data.get("content")
        if isinstance(content_blocks, list):
            texts = [
                block.get("text")
                for block in content_blocks
                if isinstance(block, dict)
                and block.get("type") == "text"
                and isinstance(block.get("text"), str)
            ]
            text = "".join(texts)
            if text:
                return text
        raise LLMProviderError("No text content found in LLM provider response.")


class GeminiProvider(_BaseProvider):
    """Google Gemini Generative Language API provider.

    Calls the ``generateContent`` endpoint.
    Auth: ``Authorization: Bearer <GEMINI_API_KEY>``.
    Text is extracted from ``candidates[].content.parts[].text``.
    """

    BASE_URL = "https://generativelanguage.googleapis.com/v1beta"
    DEFAULT_MODEL = "gemini-1.5-pro"

    def __init__(
        self,
        *,
        api_key: str | None = None,
        model: str = DEFAULT_MODEL,
        base_url: str | None = None,
        timeout: float = 60.0,
    ) -> None:
        super().__init__(timeout=timeout)
        self._api_key = api_key or os.getenv("GEMINI_API_KEY")
        self._base_url = (base_url or self.BASE_URL).rstrip("/")
        self._model = model or os.getenv("GEMINI_MODEL", self.DEFAULT_MODEL)

    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        request_id: str | None = None,
        timeout: float | None = None,
    ) -> str:
        url = f"{self._base_url}/models/{self._model}:generateContent"

        headers: dict[str, str] = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        if request_id:
            headers["x-goog-request-id"] = request_id

        system_messages = [m for m in messages if m.get("role") == "system"]
        chat_messages = [m for m in messages if m.get("role") != "system"]

        contents = [
            {
                "role": "model" if m.get("role") == "assistant" else "user",
                "parts": [{"text": m.get("content", "")}],
            }
            for m in chat_messages
        ]

        payload: dict[str, object] = {"contents": contents}
        if system_messages:
            payload["systemInstruction"] = {
                "parts": [{"text": system_messages[-1].get("content", "")}]
            }

        response = await self._post(
            url, headers=headers, payload=payload, timeout=timeout
        )

        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise _map_http_error(exc) from exc

        try:
            data = response.json()
        except ValueError as exc:
            raise LLMProviderError(
                "LLM provider returned a non-JSON response."
            ) from exc

        candidates = data.get("candidates")
        if isinstance(candidates, list) and candidates:
            first = candidates[0]
            if isinstance(first, dict):
                content = first.get("content")
                if isinstance(content, dict):
                    parts = content.get("parts")
                    if isinstance(parts, list):
                        texts = [
                            part.get("text")
                            for part in parts
                            if isinstance(part, dict)
                            and isinstance(part.get("text"), str)
                        ]
                        text = "".join(texts)
                        if text:
                            return text
        raise LLMProviderError("No text content found in LLM provider response.")


class KiloCodeGatewayProvider(_BaseProvider):
    """Kilo Code Gateway provider.

    Kilo Code Gateway exposes an OpenAI-compatible chat completions
    endpoint. Auth: ``Authorization: Bearer <KILO_API_KEY>``.
    """

    DEFAULT_BASE_URL = "https://api.kilocode.com"
    DEFAULT_MODEL = "kilo-auto/free"

    def __init__(
        self,
        *,
        api_key: str | None = None,
        model: str = DEFAULT_MODEL,
        base_url: str | None = None,
        chat_path: str = "/v1/chat/completions",
        timeout: float = 60.0,
    ) -> None:
        super().__init__(timeout=timeout)
        self._api_key = api_key or os.getenv("KILO_API_KEY")
        self._base_url = (
            base_url or os.getenv("KILO_BASE_URL") or self.DEFAULT_BASE_URL
        ).rstrip("/")
        self._model = model or os.getenv("KILO_MODEL", self.DEFAULT_MODEL)
        self._chat_path = chat_path

    async def complete(
        self,
        messages: list[dict[str, str]],
        *,
        request_id: str | None = None,
        timeout: float | None = None,
    ) -> str:
        url = f"{self._base_url}{self._chat_path}"

        headers: dict[str, str] = {"Content-Type": "application/json"}
        if self._api_key:
            headers["Authorization"] = f"Bearer {self._api_key}"
        if request_id:
            headers["Idempotency-Key"] = request_id

        payload: dict[str, object] = {
            "model": self._model,
            "messages": messages,
            "stream": False,
        }

        response = await self._post(
            url, headers=headers, payload=payload, timeout=timeout
        )

        try:
            response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise _map_http_error(exc) from exc

        try:
            data = response.json()
        except ValueError as exc:
            raise LLMProviderError(
                "LLM provider returned a non-JSON response."
            ) from exc

        content = _extract_openai_content(data)
        if not content:
            raise LLMProviderError("LLM provider returned empty response content.")
        return content


_PROVIDER_BY_NAME: dict[str, type[LLMProvider]] = {
    "openai": OpenAIProvider,
    "anthropic": AnthropicProvider,
    "gemini": GeminiProvider,
    "kilo": KiloCodeGatewayProvider,
}


def create_llm_provider(provider_name: str | None = None) -> LLMProvider:
    """Create an :class:`LLMProvider` instance by name.

    Args:
        provider_name: Provider name override. Defaults to the
            ``LLM_PROVIDER`` environment variable, then ``"openai"``.

    Returns:
        A configured :class:`LLMProvider` instance.

    Raises:
        LLMProviderError: If the provider name is unknown.
    """
    name = (provider_name or os.getenv("LLM_PROVIDER") or "openai").strip().lower()
    provider_cls = _PROVIDER_BY_NAME.get(name)
    if provider_cls is None:
        raise LLMProviderError(
            f"Unknown LLM provider: {name!r}. "
            f"Expected one of: {', '.join(sorted(_PROVIDER_BY_NAME))}."
        )
    return provider_cls()
