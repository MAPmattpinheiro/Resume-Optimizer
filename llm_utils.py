import os
import re
import json
from dotenv import load_dotenv
from models import OllamaProvider, GeminiProvider

load_dotenv()


def get_provider():
    provider_name = os.getenv("LLM_PROVIDER", "ollama").lower()
    model = os.getenv("DEFAULT_MODEL", "gemma3:4b")

    if provider_name == "gemini":
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            raise ValueError("GEMINI_API_KEY is required when LLM_PROVIDER=gemini")
        return GeminiProvider(model=model, api_key=api_key)

    return OllamaProvider(model=model)


def clean_json_response(text: str) -> str:
    """Strip markdown fences and leading/trailing whitespace from LLM JSON output."""
    text = text.strip()
    text = re.sub(r"^```(?:json)?", "", text, flags=re.MULTILINE)
    text = re.sub(r"```$", "", text, flags=re.MULTILINE)
    return text.strip()


def parse_json_response(text: str) -> dict:
    cleaned = clean_json_response(text)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        # Try to find the first { ... } block
        match = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if match:
            return json.loads(match.group(0))
        raise
