"""
Reflection / self-check stage.
"""
from __future__ import annotations

import logging
from typing import Dict

from app.llm.llm_client import LLMError, call_llm_json
from app.models.models import DraftDocument, ReflectionResult, SectionContent

logger = logging.getLogger("agent.reflection")

_SYSTEM_PROMPT = """You are the self-review module of an autonomous AI agent.
You will be shown a full draft business document and the original user
request it should satisfy. Critically review the draft:

- Does it fully address the original request?
- Is anything missing, contradictory, or too vague (e.g. leftover
  placeholders, generic filler with no substance)?
- Is the tone and structure consistent across sections?

If the draft is acceptable, return ok=true with an empty issues list.
If not, return ok=false, a short list of concrete issues, and REVISED
versions of ONLY the sections that need fixing (leave good sections out).

Respond with ONLY a JSON object of this exact shape, no other text:
{
  "ok": true or false,
  "issues": ["<issue 1>", "..."],
  "revised_sections": [
    {"heading": "<heading>", "body": "<improved content>", "table_rows": null}
  ] or null
}
"""


def reflect_and_revise(draft: DraftDocument, request: str) -> tuple[DraftDocument, str]:
    draft_text = "\n\n".join(f"## {s.heading}\n{s.body}" for s in draft.sections)
    user_prompt = (
        f"Original user request:\n\"\"\"{request}\"\"\"\n\n"
        f"Full draft document:\n\"\"\"\n{draft_text}\n\"\"\""
    )

    try:
        raw = call_llm_json(_SYSTEM_PROMPT, user_prompt, temperature=0.2)
        result = ReflectionResult(
            ok=raw.get("ok", True),
            issues=raw.get("issues", []),
            revised_sections=(
                [SectionContent(**s) for s in raw["revised_sections"]]
                if raw.get("revised_sections")
                else None
            ),
        )
    except LLMError as exc:
        logger.error("Reflection LLM call failed, skipping self-check: %s", exc)
        return draft, "Reflection step skipped (LLM unavailable); returning first-pass draft."

    if result.ok or not result.revised_sections:
        note = "Reflection passed: no issues found." if result.ok else (
            "Reflection flagged issues but returned no revisions; "
            f"kept original draft. Issues noted: {', '.join(result.issues)}"
        )
        return draft, note

    revised_by_heading: Dict[str, SectionContent] = {
        s.heading: s for s in result.revised_sections
    }
    merged_sections = [
        revised_by_heading.get(s.heading, s) for s in draft.sections
    ]
    revised_draft = DraftDocument(
        doc_type=draft.doc_type, title=draft.title, sections=merged_sections
    )
    note = (
        f"Reflection found {len(result.issues)} issue(s) and revised "
        f"{len(result.revised_sections)} section(s): {', '.join(result.issues)}"
    )
    logger.info(note)
    return revised_draft, note
