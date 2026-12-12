import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[2] / ".env")


def ask_llm(instructions: str, content: str) -> str:
    from openai import OpenAI

    with OpenAI(
        base_url="https://openrouter.ai/api/v1",
        api_key=os.environ["OPENROUTER_API_KEY"],
        timeout=25,
        max_retries=0,
    ) as client:
        response = client.chat.completions.create(
            model=os.getenv("OPENROUTER_MODEL") or "openai/gpt-4.1-mini",
            messages=[
                {"role": "system", "content": instructions},
                {"role": "user", "content": content},
            ],
            max_tokens=600,
            temperature=0,
        )
        return (response.choices[0].message.content or "").strip()
