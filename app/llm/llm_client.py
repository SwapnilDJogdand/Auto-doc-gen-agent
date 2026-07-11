"""
Thin wrapper around the Groq chat completion API.
"""
from __future__ import annotations

import json
import logging
import os
import time
from typing import Any, Dict, Optional

from groq import Groq
from dotenv import load_dotenv

load_dotenv()

logger = logging.getLogger("agent.llm_client")

MODEL_NAME = os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile")
MAX_RETRIES = 3
BASE_BACKOFF_SECONDS = 1.5


class LLMError(RuntimeError):
    """Raised when the LLM cannot produce a usable response after retries."""


def _get_client() -> Groq:
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        raise LLMError(
            "GROQ_API_KEY is not set. Add it to a .env file or environment variables before starting the server."
        )
    return Groq(api_key=api_key)


def call_llm(
    system_prompt: str,
    user_prompt: str,
    *,
    json_mode: bool = False,
    temperature: float = 0.4,
) -> str:
    client = _get_client()
    last_error: Optional[Exception] = None

    for attempt in range(1, MAX_RETRIES + 1):
        try:
            kwargs: Dict[str, Any] = dict(
                model=MODEL_NAME,
                temperature=temperature,
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": user_prompt},
                ],
            )
            if json_mode:
                kwargs["response_format"] = {"type": "json_object"}

            completion = client.chat.completions.create(**kwargs)
            content = completion.choices[0].message.content
            if not content or not content.strip():
                raise LLMError("Empty response from LLM")
            return content

        except Exception as exc:  # noqa: BLE001
            last_error = exc
            wait = BASE_BACKOFF_SECONDS * attempt
            logger.warning(
                "LLM call failed (attempt %s/%s): %s. Retrying in %.1fs",
                attempt, MAX_RETRIES, exc, wait,
            )
            if attempt < MAX_RETRIES:
                time.sleep(wait)

    raise LLMError(f"LLM call failed after {MAX_RETRIES} attempts: {last_error}")


def call_llm_json(
    system_prompt: str,
    user_prompt: str,
    *,
    temperature: float = 0.3,
) -> Dict[str, Any]:
    raw = call_llm(system_prompt, user_prompt, json_mode=True, temperature=temperature)
    try:
        return json.loads(_strip_code_fences(raw))
    except json.JSONDecodeError as exc:
        logger.warning("JSON parse failed, attempting repair pass: %s", exc)
        repair_prompt = (
            "The following text was supposed to be valid JSON but failed to parse. "
            "Return ONLY the corrected, valid JSON object and nothing else:\n\n"
            f"{raw}"
        )
        repaired = call_llm(
            "You are a JSON repair tool. Output only valid JSON, no prose.",
            repair_prompt,
            json_mode=True,
            temperature=0.0,
        )
        try:
            return json.loads(_strip_code_fences(repaired))
        except json.JSONDecodeError as exc2:
            raise LLMError(f"Could not parse JSON even after repair: {exc2}")


def _strip_code_fences(text: str) -> str:
    text = text.strip()
    if text.startswith("```"):
        text = text.split("```")[1] if text.count("```") >= 2 else text.strip("`")
        text = text.replace("json", "", 1).strip() if text.lower().startswith("json") else text
    return text.strip()
