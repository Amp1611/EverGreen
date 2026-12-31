from abc import ABC, abstractmethod

import requests


class ProviderError(Exception):
    pass


class AuthError(ProviderError):
    pass


class RateLimitError(ProviderError):
    def __init__(self, message, retry_after=None):
        super().__init__(message)
        self.retry_after = retry_after


class UnavailableError(ProviderError):
    pass


class Provider(ABC):
    name = "provider"
    model = ""

    @abstractmethod
    def is_configured(self):
        ...

    @abstractmethod
    def chat(self, messages):
        ...


def _retry_after(response):
    value = response.headers.get("Retry-After")
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


class OpenAICompatibleProvider(Provider):
    def __init__(self, name, base_url, model, api_key="", requires_key=True, timeout=60):
        self.name = name
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.api_key = api_key
        self.requires_key = requires_key
        self.timeout = timeout

    def is_configured(self):
        if self.requires_key:
            return bool(self.api_key)
        return True

    def chat(self, messages):
        url = f"{self.base_url}/chat/completions"
        headers = {"Content-Type": "application/json"}
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        payload = {"model": self.model, "messages": messages}
        try:
            response = requests.post(
                url, headers=headers, json=payload, timeout=self.timeout
            )
        except requests.RequestException as exc:
            raise UnavailableError(
                f"{self.name}: could not reach the service ({exc.__class__.__name__})"
            ) from exc
        return self._parse(response)

    def _parse(self, response):
        status = response.status_code
        if status == 429:
            raise RateLimitError(
                f"{self.name}: rate limit reached", _retry_after(response)
            )
        if status in (401, 403):
            raise AuthError(f"{self.name}: API key rejected (HTTP {status})")
        if status >= 500:
            raise UnavailableError(f"{self.name}: server error (HTTP {status})")
        if status != 200:
            raise ProviderError(f"{self.name}: HTTP {status}: {response.text[:200]}")
        try:
            text = response.json()["choices"][0]["message"]["content"]
        except (ValueError, KeyError, IndexError, TypeError) as exc:
            raise ProviderError(f"{self.name}: unexpected response format") from exc
        if not text or not str(text).strip():
            raise ProviderError(f"{self.name}: empty reply")
        return text
