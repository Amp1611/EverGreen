from backend.providers import all_providers
from backend.providers.base import ProviderError

MESSAGES = [{"role": "user", "content": "Say hello in one short sentence."}]

for provider in all_providers():
    label = f"{provider.name} ({provider.model})"
    if not provider.is_configured():
        print(f"{label}: no API key set, skipped")
        continue
    try:
        print(f"{label}: {provider.chat(MESSAGES)}")
    except ProviderError as exc:
        print(f"{label}: FAILED - {exc}")
