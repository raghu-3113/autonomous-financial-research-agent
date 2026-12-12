import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


class InvalidRouterKey(ValueError):
    """Avoid forwarding credentials meant for another service."""


def model_name() -> str:
    return os.getenv("OPENROUTER_MODEL", "").strip() or "openrouter/free"


def model_error(error: Exception) -> str:
    """Only return fixed messages. Provider errors can contain credentials or prompts."""
    from openai import APIConnectionError, APITimeoutError

    if isinstance(error, InvalidRouterKey):
        return "Use a key from openrouter.ai/settings/keys in OPENROUTER_API_KEY and restart Streamlit."
    if isinstance(error, (APITimeoutError, TimeoutError)):
        return "OpenRouter timed out. Try again in a minute."
    if isinstance(error, APIConnectionError):
        return "Could not reach OpenRouter. Check your internet connection."
    messages = {
        400: "OpenRouter rejected the request (400). Check OPENROUTER_MODEL.",
        401: "OpenRouter rejected the key (401). Check OPENROUTER_API_KEY and restart Streamlit.",
        402: "OpenRouter reported insufficient credits (402). Check your model and key limits.",
        403: "OpenRouter denied access (403). Check your key permissions and provider settings.",
        404: "No matching endpoint (404). Check OPENROUTER_MODEL and OpenRouter privacy settings.",
        429: "OpenRouter rate limit reached (429). Wait before retrying or check your daily quota.",
        502: "The model provider failed (502). Try again later.",
        503: "No model provider is available (503). Try again later.",
    }
    return messages.get(
        getattr(error, "status_code", None), "OpenRouter analysis failed."
    )


def ask_llm(instructions: str, content: str) -> str:
    from openai import OpenAI

    key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not key.startswith("sk-or-"):
        raise InvalidRouterKey
    with OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=key,
        timeout=60,
        max_retries=0,
    ) as client:
        response = client.chat.completions.create(
            model=model_name(),
            messages=[
                {"role": "system", "content": instructions},
                {"role": "user", "content": content},
            ],
            max_tokens=600,
            temperature=0,
        )
        if not response.choices:
            return ""
        return (response.choices[0].message.content or "").strip()
