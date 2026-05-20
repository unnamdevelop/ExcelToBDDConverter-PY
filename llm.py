"""
llm.py — Call OpenAI GPT-4o and parse the JSON response
API key is loaded from the .env file via python-dotenv
"""
import os
import json
import re
import httpx
from dotenv import load_dotenv

load_dotenv()

OPENAI_API_URL = "https://api.openai.com/v1/chat/completions"
MODEL = "gpt-4o"
MAX_TOKENS = 6000


def _get_api_key() -> str:
    key = os.getenv("OPENAI_API_KEY", "")
    if not key or key == "YOUR_OPENAI_API_KEY" or len(key) < 10:
        raise ValueError(
            "OpenAI API key not set. "
            "Open the .env file and set OPENAI_API_KEY=your_actual_key"
        )
    return key


async def call_llm(prompt: str) -> str:
    """
    Send the prompt to GPT-4o and return the raw response text.
    Uses async httpx so FastAPI stays non-blocking.
    """
    api_key = _get_api_key()

    payload = {
        "model": MODEL,
        "max_tokens": MAX_TOKENS,
        "temperature": 0,
        "messages": [
            {
                "role": "system",
                "content": "You are a Senior QA Automation Engineer. Return only valid JSON arrays."
            },
            {
                "role": "user",
                "content": prompt
            }
        ]
    }

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }

    async with httpx.AsyncClient(timeout=120.0) as client:
        response = await client.post(OPENAI_API_URL, json=payload, headers=headers)
        data = response.json()

    if "error" in data:
        raise RuntimeError(f"OpenAI error: {data['error'].get('message', str(data['error']))}")

    choices = data.get("choices", [])
    if not choices:
        raise RuntimeError("OpenAI returned no choices in the response.")

    return choices[0]["message"]["content"]


def parse_json_response(raw: str) -> list:
    """
    Extract and parse the JSON array from GPT-4o's raw response.
    Mirrors the original parseJSON() from llm.js.
    """
    # Strip markdown code fences if present
    clean = re.sub(r"```json|```", "", raw, flags=re.IGNORECASE).strip()

    # Find the outermost JSON array
    start = clean.find("[")
    end = clean.rfind("]")

    if start == -1 or end == -1:
        raise ValueError("AI returned invalid JSON — no array found. Check server logs.")

    clean = clean[start: end + 1]

    try:
        result = json.loads(clean)
    except json.JSONDecodeError as e:
        raise ValueError(f"AI returned malformed JSON: {e}")

    if not isinstance(result, list) or len(result) == 0:
        raise ValueError("AI returned an empty or non-array JSON response.")

    return result
