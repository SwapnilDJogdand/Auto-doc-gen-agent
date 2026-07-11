"""
Executor stage: takes the AgentPlan and produces actual section content.
"""
from __future__ import annotations

import logging
from typing import List

from app.llm.llm_client import LLMError, call_llm_json
from app.models.models import AgentPlan, DraftDocument, SectionContent
from app.documents.templates import get_template

logger = logging.getLogger("agent.executor")

_SYSTEM_PROMPT = """You are the execution module of an autonomous AI agent
writing a professional business document titled "{title}" ({doc_type}).

You will be given ONE section to write. Use realistic, plausible mock data
where specifics are not provided (names, dates, numbers) -- never leave
placeholders like "[insert name]". Keep the tone professional and concise.

If, and only if, this section naturally contains tabular data (e.g. an
attendee list, a timeline, a pricing table), also return it as rows.

Respond with ONLY a JSON object of this exact shape, no other text:
{{
  "heading": "<section heading>",
  "body": "<2-5 sentences or short bullet-style paragraph, plain text>",
  "table_rows": [["col1", "col2"], ["row1col1", "row1col2"]] or null
}}
"""


def _fallback_section(heading: str) -> SectionContent:
    return SectionContent(
        heading=heading,
        body=(
            f"[Content for '{heading}' could not be generated automatically "
            "and requires manual follow-up.]"
        ),
    )


def _generate_section(title: str, doc_type: str, heading: str, request: str) -> SectionContent:
    system_prompt = _SYSTEM_PROMPT.format(title=title, doc_type=doc_type)
    user_prompt = (
        f"Original user request:\n\"\"\"{request}\"\"\"\n\n"
        f"Write the section: \"{heading}\""
    )
    try:
        raw = call_llm_json(system_prompt, user_prompt)
        return SectionContent(
            heading=raw.get("heading", heading),
            body=raw.get("body", ""),
            table_rows=raw.get("table_rows"),
        )
    except LLMError as exc:
        logger.error("Executor failed for section '%s': %s", heading, exc)
        return _fallback_section(heading)


def execute_plan(plan: AgentPlan, request: str) -> DraftDocument:
    section_headings: List[str] = get_template(plan.doc_type)
    sections = [
        _generate_section(plan.title, plan.doc_type, heading, request)
        for heading in section_headings
    ]
    return DraftDocument(doc_type=plan.doc_type, title=plan.title, sections=sections)
