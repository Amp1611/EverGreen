import os

from .base import OpenAICompatibleProvider


class GeminiProvider(OpenAICompatibleProvider):
    def __init__(self):
        super().__init__(
            name="gemini",
            base_url="https://generativelanguage.googleapis.com/v1beta/openai",
            model=os.environ.get("GEMINI_MODEL") or "gemini-flash-latest",
            api_key=os.environ.get("GEMINI_API_KEY", ""),
        )
