"""Thin wrapper around the LLM API, so the rest of the code does not depend on a provider.

Run `python -m src.llm` to list the Gemini models your key can access.
"""
import json
import os
import time

from src import config


class GeminiClient:
    def __init__(self, model: str = config.MODEL, temperature: float = config.TEMPERATURE):
        from google import genai  # imported here so --mock runs work without the SDK

        api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise RuntimeError("Set GEMINI_API_KEY in .env (see .env.example).")
        self.client = genai.Client(api_key=api_key)
        self.model = model
        self.temperature = temperature

    def generate(self, system: str, prompt: str, retries: int = 3) -> str:
        from google.genai import types

        cfg = types.GenerateContentConfig(
            system_instruction=system,
            temperature=self.temperature,
            response_mime_type="application/json",
        )
        for attempt in range(1, retries + 1):
            try:
                response = self.client.models.generate_content(
                    model=self.model, contents=prompt, config=cfg
                )
                self.last_model_version = getattr(response, "model_version", None)
                return response.text or ""
            except Exception as exc:  # rate limits, transient network errors
                if attempt == retries:
                    raise
                wait = 2 ** attempt * 5
                print(f"  API error ({exc}); retrying in {wait}s...")
                time.sleep(wait)
        return ""


class MockClient:
    """Returns a fixed answer. Used by --mock to test the pipeline without an API key."""

    model = "mock"
    temperature = 0.0

    def generate(self, system: str, prompt: str, retries: int = 3) -> str:
        return json.dumps({
            "conflicting_claim": "Mock claim.",
            "conflict_type": "contradictory_results",
            "explanation": "This is a mock answer. It only tests the pipeline.",
        })


def get_client(mock: bool = False, model: str | None = None):
    if mock:
        return MockClient()
    return GeminiClient(model=model or config.MODEL)


if __name__ == "__main__":
    from google import genai

    client = genai.Client(api_key=os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"))
    for m in client.models.list():
        actions = getattr(m, "supported_actions", None) or []
        if not actions or "generateContent" in actions:
            print(m.name)
