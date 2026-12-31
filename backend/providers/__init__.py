from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")

from .gemini import GeminiProvider
from .groq import GroqProvider


def all_providers():
    return [GeminiProvider(), GroqProvider()]


def get_providers():
    return [p for p in all_providers() if p.is_configured()]
