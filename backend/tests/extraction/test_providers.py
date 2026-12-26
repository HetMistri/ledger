"""Unit tests for multi-LLM provider adapters with mocked httpx.

These tests exercise each provider's request construction, auth headers,
response parsing, and error mapping without making any real network call.
"""

from __future__ import annotations

import asyncio
from unittest.mock import AsyncMock, MagicMock

import httpx
import pytest

from app.extraction.client import (
    LLMProviderError,
    LLMTimeoutError,
)
from app.extraction.providers import (
    AnthropicProvider,
    GeminiProvider,
    KiloCodeGatewayProvider,
    OpenAIProvider,
    create_llm_provider,
)


def _make_response(
    status_code: int = 200,
    json_data: dict | None = None,
) -> MagicMock:
    """Build a mock httpx.Response."""
    response = MagicMock()
    response.status_code = status_code
    response.json.return_value = json_data if json_data is not None else {}
    response.raise_for_status = MagicMock()
    if status_code >= 400:
        request = MagicMock()
        response.raise_for_status.side_effect = httpx.HTTPStatusError(
            "boom", request=request, response=response
        )
    return response


def _install_mock(provider, response: MagicMock) -> AsyncMock:
    """Replace the provider's transport POST with a mock and return it."""
    mock = AsyncMock(return_value=response)
    provider.client.post = mock
    return mock


def _run(coro):
    return asyncio.run(coro)


# ---------------------------------------------------------------------------
# OpenAIProvider
# ---------------------------------------------------------------------------


def test_openai_success_returns_text():
    provider = OpenAIProvider(api_key="sk-test-openai")
    response = _make_response(
        200,
        {"choices": [{"message": {"content": "Extracted clause text"}}]},
    )
    post = _install_mock(provider, response)

    result = _run(
        provider.complete(
            [{"role": "user", "content": "Extract the clause."}],
            request_id="req-123",
        )
    )

    assert result == "Extracted clause text"
    kwargs = post.call_args.kwargs
    assert kwargs["headers"]["Authorization"] == "Bearer sk-test-openai"
    assert kwargs["headers"]["Idempotency-Key"] == "req-123"
    assert kwargs["json"]["model"] == "gpt-4o"
    assert kwargs["json"]["stream"] is False
    assert kwargs["json"]["messages"] == [{"role": "user", "content": "Extract the clause."}]


def test_openai_reads_api_key_from_env(monkeypatch):
    monkeypatch.setenv("OPENAI_API_KEY", "sk-env-key")
    provider = OpenAIProvider()
    response = _make_response(200, {"choices": [{"message": {"content": "ok"}}]})
    _install_mock(provider, response)

    _run(provider.complete([{"role": "user", "content": "x"}]))

    assert provider.client.post.call_args.kwargs["headers"]["Authorization"] == (
        "Bearer sk-env-key"
    )


def test_openai_429_is_retryable_error():
    provider = OpenAIProvider(api_key="sk-test")
    response = _make_response(429, {"error": {"message": "rate limited"}})
    _install_mock(provider, response)

    with pytest.raises(LLMProviderError) as exc:
        _run(provider.complete([{"role": "user", "content": "x"}]))

    assert exc.value.status_code == 429


def test_openai_500_is_retryable_error():
    provider = OpenAIProvider(api_key="sk-test")
    response = _make_response(500, {"error": {"message": "server error"}})
    _install_mock(provider, response)

    with pytest.raises(LLMProviderError) as exc:
        _run(provider.complete([{"role": "user", "content": "x"}]))

    assert exc.value.status_code == 500


def test_openai_400_is_permanent_error():
    provider = OpenAIProvider(api_key="sk-test")
    response = _make_response(400, {"error": {"message": "bad request"}})
    _install_mock(provider, response)

    with pytest.raises(LLMProviderError) as exc:
        _run(provider.complete([{"role": "user", "content": "x"}]))

    assert exc.value.status_code == 400


def test_openai_timeout_maps_to_llm_timeout_error():
    provider = OpenAIProvider(api_key="sk-test")
    provider.client.post = AsyncMock(side_effect=httpx.TimeoutException("read timeout"))

    with pytest.raises(LLMTimeoutError):
        _run(provider.complete([{"role": "user", "content": "x"}]))


def test_openai_network_error_maps_to_provider_error():
    provider = OpenAIProvider(api_key="sk-test")
    provider.client.post = AsyncMock(side_effect=httpx.ConnectError("dns failure"))

    with pytest.raises(LLMProviderError) as exc:
        _run(provider.complete([{"role": "user", "content": "x"}]))

    assert exc.value.status_code is None


def test_openai_empty_content_raises():
    provider = OpenAIProvider(api_key="sk-test")
    response = _make_response(200, {"choices": [{"message": {"content": ""}}]})
    _install_mock(provider, response)

    with pytest.raises(LLMProviderError):
        _run(provider.complete([{"role": "user", "content": "x"}]))


# ---------------------------------------------------------------------------
# AnthropicProvider
# ---------------------------------------------------------------------------


def test_anthropic_success_returns_text_from_content_array():
    provider = AnthropicProvider(api_key="sk-ant-test")
    response = _make_response(
        200,
        {
            "content": [
                {"type": "text", "text": "Extracted "},
                {"type": "text", "text": "addendum text."},
                {"type": "image", "source": {"type": "base64"}},
            ]
        },
    )
    post = _install_mock(provider, response)

    result = _run(
        provider.complete(
            [
                {"role": "system", "content": "System instructions."},
                {"role": "user", "content": "Extract the addendum."},
            ]
        )
    )

    assert result == "Extracted addendum text."
    kwargs = post.call_args.kwargs
    assert kwargs["headers"]["x-api-key"] == "sk-ant-test"
    assert kwargs["headers"]["anthropic-version"] == "2023-06-01"
    # System role is separated into the top-level "system" field.
    assert kwargs["json"]["system"] == "System instructions."
    assert kwargs["json"]["messages"] == [
        {"role": "user", "content": "Extract the addendum."}
    ]


def test_anthropic_reads_api_key_from_env(monkeypatch):
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-env")
    provider = AnthropicProvider()
    response = _make_response(200, {"content": [{"type": "text", "text": "ok"}]})
    _install_mock(provider, response)

    _run(provider.complete([{"role": "user", "content": "x"}]))

    assert provider.client.post.call_args.kwargs["headers"]["x-api-key"] == (
        "sk-ant-env"
    )


def test_anthropic_401_is_permanent_error():
    provider = AnthropicProvider(api_key="sk-ant-test")
    response = _make_response(401, {"error": {"message": "invalid key"}})
    _install_mock(provider, response)

    with pytest.raises(LLMProviderError) as exc:
        _run(provider.complete([{"role": "user", "content": "x"}]))

    assert exc.value.status_code == 401


def test_anthropic_timeout_maps_to_llm_timeout_error():
    provider = AnthropicProvider(api_key="sk-ant-test")
    provider.client.post = AsyncMock(side_effect=httpx.TimeoutException("timeout"))

    with pytest.raises(LLMTimeoutError):
        _run(provider.complete([{"role": "user", "content": "x"}]))


# ---------------------------------------------------------------------------
# GeminiProvider
# ---------------------------------------------------------------------------


def test_gemini_success_returns_text_from_candidates():
    provider = GeminiProvider(api_key="gemini-test-key")
    response = _make_response(
        200,
        {
            "candidates": [
                {
                    "content": {
                        "parts": [
                            {"text": "Gemini clause extraction result."}
                        ]
                    }
                }
            ]
        },
    )
    post = _install_mock(provider, response)

    result = _run(
        provider.complete(
            [{"role": "user", "content": "Extract the clause."}],
            request_id="gemini-req-1",
        )
    )

    assert result == "Gemini clause extraction result."
    kwargs = post.call_args.kwargs
    assert kwargs["headers"]["Authorization"] == "Bearer gemini-test-key"
    assert kwargs["headers"]["x-goog-request-id"] == "gemini-req-1"
    assert kwargs["json"]["contents"] == [
        {"role": "user", "parts": [{"text": "Extract the clause."}]}
    ]


def test_gemini_reads_api_key_from_env(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "gemini-env-key")
    provider = GeminiProvider()
    response = _make_response(
        200, {"candidates": [{"content": {"parts": [{"text": "ok"}]}}]}
    )
    _install_mock(provider, response)

    _run(provider.complete([{"role": "user", "content": "x"}]))

    assert provider.client.post.call_args.kwargs["headers"]["Authorization"] == (
        "Bearer gemini-env-key"
    )


def test_gemini_503_is_retryable_error():
    provider = GeminiProvider(api_key="gemini-test-key")
    response = _make_response(503, {"error": {"message": "overloaded"}})
    _install_mock(provider, response)

    with pytest.raises(LLMProviderError) as exc:
        _run(provider.complete([{"role": "user", "content": "x"}]))

    assert exc.value.status_code == 503


# ---------------------------------------------------------------------------
# KiloCodeGatewayProvider
# ---------------------------------------------------------------------------


def test_kilo_success_returns_text():
    provider = KiloCodeGatewayProvider(api_key="kilo-test-key")
    response = _make_response(
        200, {"choices": [{"message": {"content": "Kilo extraction result"}}]}
    )
    post = _install_mock(provider, response)

    result = _run(
        provider.complete([{"role": "user", "content": "Extract via Kilo."}])
    )

    assert result == "Kilo extraction result"
    kwargs = post.call_args.kwargs
    assert kwargs["headers"]["Authorization"] == "Bearer kilo-test-key"
    assert kwargs["json"]["model"] == "kilo-auto/free"
    assert kwargs["json"]["messages"] == [{"role": "user", "content": "Extract via Kilo."}]


def test_kilo_reads_api_key_from_env(monkeypatch):
    monkeypatch.setenv("KILO_API_KEY", "kilo-env-key")
    provider = KiloCodeGatewayProvider()
    response = _make_response(200, {"choices": [{"message": {"content": "ok"}}]})
    _install_mock(provider, response)

    _run(provider.complete([{"role": "user", "content": "x"}]))

    assert provider.client.post.call_args.kwargs["headers"]["Authorization"] == (
        "Bearer kilo-env-key"
    )


def test_kilo_429_is_retryable_error():
    provider = KiloCodeGatewayProvider(api_key="kilo-test-key")
    response = _make_response(429, {"error": {"message": "rate limited"}})
    _install_mock(provider, response)

    with pytest.raises(LLMProviderError) as exc:
        _run(provider.complete([{"role": "user", "content": "x"}]))

    assert exc.value.status_code == 429


# ---------------------------------------------------------------------------
# Factory
# ---------------------------------------------------------------------------


def test_factory_defaults_to_openai(monkeypatch):
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    provider = create_llm_provider()
    assert isinstance(provider, OpenAIProvider)


def factory_provider_by_env(monkeypatch, name, expected_cls):
    monkeypatch.setenv("LLM_PROVIDER", name)
    provider = create_llm_provider()
    assert isinstance(provider, expected_cls)


def test_factory_openai_from_env(monkeypatch):
    factory_provider_by_env(monkeypatch, "openai", OpenAIProvider)


def test_factory_anthropic_from_env(monkeypatch):
    factory_provider_by_env(monkeypatch, "anthropic", AnthropicProvider)


def test_factory_gemini_from_env(monkeypatch):
    factory_provider_by_env(monkeypatch, "gemini", GeminiProvider)


def test_factory_kilo_from_env(monkeypatch):
    factory_provider_by_env(monkeypatch, "kilo", KiloCodeGatewayProvider)


def test_factory_explicit_argument_overrides_env(monkeypatch):
    monkeypatch.setenv("LLM_PROVIDER", "anthropic")
    provider = create_llm_provider("gemini")
    assert isinstance(provider, GeminiProvider)


def test_factory_unknown_provider_raises():
    with pytest.raises(LLMProviderError):
        create_llm_provider("not-a-real-provider")


# ---------------------------------------------------------------------------
# Lifecycle
# ---------------------------------------------------------------------------


def test_providers_can_be_closed():
    for provider in (
        OpenAIProvider(api_key="k1"),
        AnthropicProvider(api_key="k2"),
        GeminiProvider(api_key="k3"),
        KiloCodeGatewayProvider(api_key="k4"),
    ):
        _run(provider.aclose())
