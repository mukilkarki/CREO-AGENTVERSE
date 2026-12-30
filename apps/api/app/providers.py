"""Model engine: every provider is reached through the OpenAI-compatible chat API."""
from dataclasses import dataclass

import httpx

from .config import get_settings


class ProviderError(Exception):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code, self.message = code, message


@dataclass(frozen=True)
class Provider:
    id: str
    label: str
    base_url: str
    api_key: str
    default_model: str
    needs_key: bool = True

    @property
    def configured(self) -> bool:
        return bool(self.base_url) and (bool(self.api_key) or not self.needs_key)


@dataclass(frozen=True)
class Completion:
    text: str
    model: str
    prompt_tokens: int | None
    completion_tokens: int | None


def registry() -> dict[str, Provider]:
    s = get_settings()
    items = [
        Provider("gemini", "Google Gemini", "https://generativelanguage.googleapis.com/v1beta/openai",
                 s.gemini_api_key, s.gemini_model),
        Provider("groq", "Groq", "https://api.groq.com/openai/v1", s.groq_api_key, s.groq_model),
        Provider("openrouter", "OpenRouter", "https://openrouter.ai/api/v1",
                 s.openrouter_api_key, s.openrouter_model),
        Provider("ollama", "Ollama (remote server)",
                 f"{s.ollama_base_url.rstrip('/')}/v1" if s.ollama_base_url else "",
                 "", s.ollama_model, needs_key=False),
        Provider("custom", "Custom OpenAI-compatible", s.custom_base_url.rstrip("/"),
                 s.custom_api_key, s.custom_model, needs_key=False),
    ]
    return {p.id: p for p in items}


def _transport() -> httpx.BaseTransport | None:
    return None  # tests replace this


def _request(provider: Provider, method: str, path: str, timeout: float, **kw) -> dict:
    headers = {"Authorization": f"Bearer {provider.api_key}"} if provider.api_key else {}
    try:
        with httpx.Client(timeout=timeout, transport=_transport()) as client:
            res = client.request(method, provider.base_url + path, headers=headers, **kw)
    except httpx.TimeoutException:
        raise ProviderError("provider_timeout", f"{provider.label} did not answer in time.")
    except httpx.HTTPError:
        raise ProviderError("provider_unreachable", f"Could not reach {provider.label}.")
    if res.status_code != 200:
        reason = {401: "rejected the API key", 403: "refused access", 404: "does not know this model",
                  429: "quota or rate limit is exhausted"}.get(res.status_code, "returned an error")
        raise ProviderError("provider_error", f"{provider.label} {reason} (HTTP {res.status_code}).")
    try:
        return res.json()
    except ValueError:
        raise ProviderError("provider_error", f"{provider.label} sent an unreadable response.")


def _require(provider_id: str) -> Provider:
    provider = registry().get(provider_id)
    if not provider:
        raise ProviderError("unknown_provider", f"Unknown provider '{provider_id}'.")
    if not provider.configured:
        raise ProviderError("provider_unconfigured",
                            f"{provider.label} is not configured on the server.")
    return provider


def list_models(provider_id: str) -> list[str]:
    data = _request(_require(provider_id), "GET", "/models", 20)
    try:
        return sorted(m["id"] for m in data["data"])
    except (KeyError, TypeError):
        raise ProviderError("provider_error", "The provider's model list was not understood.")


def complete(provider_id: str, model: str, messages: list[dict], temperature: float,
             max_tokens: int, timeout: float) -> Completion:
    provider = _require(provider_id)
    model = model or provider.default_model
    if not model:
        raise ProviderError("no_model", f"Choose a model name for {provider.label}.")
    data = _request(provider, "POST", "/chat/completions", timeout, json={
        "model": model, "messages": messages, "temperature": temperature, "max_tokens": max_tokens})
    try:
        text = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        text = None
    if not text:
        raise ProviderError("empty_response",
                            "The model returned no text. Try raising the agent's max output tokens.")
    usage = data.get("usage") or {}
    return Completion(text, data.get("model") or model,
                      usage.get("prompt_tokens"), usage.get("completion_tokens"))
