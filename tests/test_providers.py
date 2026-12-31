import os
import unittest
from unittest.mock import patch

import requests

from backend.providers.base import (
    AuthError,
    OpenAICompatibleProvider,
    ProviderError,
    RateLimitError,
    UnavailableError,
)
from backend.providers.gemini import GeminiProvider
from backend.providers.groq import GroqProvider

MESSAGES = [{"role": "user", "content": "hi"}]
POST = "backend.providers.base.requests.post"


class FakeResponse:
    def __init__(self, status_code=200, payload=None, text="", headers=None):
        self.status_code = status_code
        self._payload = payload
        self.text = text
        self.headers = headers or {}

    def json(self):
        if self._payload is None:
            raise ValueError("no json")
        return self._payload


def ok(text):
    return FakeResponse(
        200, {"choices": [{"message": {"role": "assistant", "content": text}}]}
    )


def make(api_key="k"):
    return OpenAICompatibleProvider(
        "test", "https://example.com/v1/", "m1", api_key=api_key
    )


class TestAdapter(unittest.TestCase):
    def test_success_and_request_shape(self):
        with patch(POST, return_value=ok("hello")) as mock_post:
            self.assertEqual(make().chat(MESSAGES), "hello")
        args, kwargs = mock_post.call_args
        self.assertEqual(args[0], "https://example.com/v1/chat/completions")
        self.assertEqual(kwargs["headers"]["Authorization"], "Bearer k")
        self.assertEqual(kwargs["json"], {"model": "m1", "messages": MESSAGES})

    def test_no_key_means_no_auth_header(self):
        local = OpenAICompatibleProvider(
            "local", "http://localhost:11434/v1", "llama", requires_key=False
        )
        self.assertTrue(local.is_configured())
        with patch(POST, return_value=ok("hi")) as mock_post:
            local.chat(MESSAGES)
        self.assertNotIn("Authorization", mock_post.call_args.kwargs["headers"])

    def test_is_configured(self):
        self.assertFalse(make("").is_configured())
        self.assertTrue(make("k").is_configured())

    def test_rate_limit_with_retry_after(self):
        resp = FakeResponse(429, headers={"Retry-After": "12"})
        with patch(POST, return_value=resp):
            with self.assertRaises(RateLimitError) as ctx:
                make().chat(MESSAGES)
        self.assertEqual(ctx.exception.retry_after, 12.0)

    def test_rate_limit_without_retry_after(self):
        with patch(POST, return_value=FakeResponse(429)):
            with self.assertRaises(RateLimitError) as ctx:
                make().chat(MESSAGES)
        self.assertIsNone(ctx.exception.retry_after)

    def test_bad_key_raises_auth_error(self):
        for status in (401, 403):
            with patch(POST, return_value=FakeResponse(status)):
                with self.assertRaises(AuthError):
                    make().chat(MESSAGES)

    def test_server_error_raises_unavailable(self):
        with patch(POST, return_value=FakeResponse(503)):
            with self.assertRaises(UnavailableError):
                make().chat(MESSAGES)

    def test_timeout_and_connection_errors_raise_unavailable(self):
        for exc in (requests.Timeout(), requests.ConnectionError()):
            with patch(POST, side_effect=exc):
                with self.assertRaises(UnavailableError):
                    make().chat(MESSAGES)

    def test_other_http_error_is_plain_provider_error(self):
        resp = FakeResponse(400, text="bad model name")
        with patch(POST, return_value=resp):
            with self.assertRaises(ProviderError) as ctx:
                make().chat(MESSAGES)
        self.assertIs(type(ctx.exception), ProviderError)

    def test_malformed_replies_raise_provider_error(self):
        bad = [
            FakeResponse(200, {"choices": []}),
            FakeResponse(200, payload=None),
            FakeResponse(200, {"choices": [{"message": {"content": None}}]}),
            FakeResponse(200, {"choices": [{"message": {"content": "   "}}]}),
        ]
        for resp in bad:
            with patch(POST, return_value=resp):
                with self.assertRaises(ProviderError):
                    make().chat(MESSAGES)

    def test_all_errors_share_one_base_class(self):
        for cls in (AuthError, RateLimitError, UnavailableError):
            self.assertTrue(issubclass(cls, ProviderError))


class TestProviderConfig(unittest.TestCase):
    def test_groq_defaults(self):
        with patch.dict(os.environ, {"GROQ_API_KEY": "x"}):
            os.environ.pop("GROQ_MODEL", None)
            p = GroqProvider()
        self.assertEqual(p.name, "groq")
        self.assertTrue(p.base_url.endswith("/openai/v1"))
        self.assertEqual(p.model, "openai/gpt-oss-20b")
        self.assertTrue(p.is_configured())

    def test_groq_model_override(self):
        with patch.dict(os.environ, {"GROQ_API_KEY": "x", "GROQ_MODEL": "my-model"}):
            self.assertEqual(GroqProvider().model, "my-model")

    def test_groq_without_key_is_not_configured(self):
        with patch.dict(os.environ, {"GROQ_API_KEY": ""}):
            self.assertFalse(GroqProvider().is_configured())

    def test_gemini_defaults_and_override(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": "x"}):
            os.environ.pop("GEMINI_MODEL", None)
            p = GeminiProvider()
            self.assertEqual(p.name, "gemini")
            self.assertTrue(p.is_configured())
            self.assertIn("generativelanguage.googleapis.com", p.base_url)
        with patch.dict(os.environ, {"GEMINI_API_KEY": "x", "GEMINI_MODEL": "other"}):
            self.assertEqual(GeminiProvider().model, "other")

    def test_gemini_without_key_is_not_configured(self):
        with patch.dict(os.environ, {"GEMINI_API_KEY": ""}):
            self.assertFalse(GeminiProvider().is_configured())


if __name__ == "__main__":
    unittest.main()
