import os

from .base import OpenAICompatibleProvider


class GroqProvider(OpenAICompatibleProvider):
    def __init__(self):
        super().__init__(
            name="groq",
            base_url="https://api.groq.com/openai/v1",
            model=os.environ.get("GROQ_MODEL") or "openai/gpt-oss-20b",
            api_key=os.environ.get("GROQ_API_KEY", ""),
        )
