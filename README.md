# EverGreen

A chat app that keeps your conversation history on your own machine and
automatically switches to another model when one hits its usage limit.
Built for people who rely on free tiers and local models.

## Status

Under active development. Stages 1 to 3 are done: project setup, the SQLite history layer, and the Gemini and Groq provider adapters. Next up: the router with automatic fallback.
## Planned features

- Persistent conversation history (SQLite)
- Multiple providers behind one interface (Gemini, Groq, OpenRouter, Claude API, Ollama)
- Automatic fallback with cooldowns when a provider is rate-limited
- Summarize and continue for long chats
- Export and import of conversations
- Usage tracking per provider

## Setup

1. Install Python 3.10 or newer.
2. Create and activate a virtual environment, then install the packages:
   ```
   python -m venv .venv
   .venv\Scripts\activate
   python -m pip install -r requirements.txt
   ```
3. Copy `.env.example` to `.env` and add your free API keys (Gemini from aistudio.google.com, Groq from console.groq.com). Never commit `.env`.
4. Check that your providers respond:
   ```
   python try_providers.py
   ```
5. Run the tests:
   ```
   python -m unittest discover -s tests -v
   ```

## License

MIT