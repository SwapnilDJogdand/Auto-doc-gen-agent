"""
Planner stage: turns a raw natural-language request into a structured
AgentPlan (doc_type, title, assumptions, ordered steps).
"""
from __future__ import annotations

import logging
from typing import Any, Dict

from app.llm.llm_client import LLMError, call_llm_json
from app.models.models import AgentPlan, PlanStep
from app.documents.templates import get_template, known_doc_types

logger = logging.getLogger("agent.planner")

_SYSTEM_PROMPT = """You are the planning module of an autonomous AI agent.
Given a user's natural language request, you must decide:
1. Which single document type BEST fits the request. You MUST choose one
   value from this exact list: {doc_types}
2. A short, professional title for the document.
3. Any assumptions you had to make because the request was ambiguous,
   incomplete, or under-specified (empty list if none were needed).
4. An ordered list of 4-6 execution steps this agent will perform to
   produce the final document. Steps should read like a real task list,
   e.g. "Draft attendee list and agenda", not vague filler.

Respond with ONLY a JSON object of this exact shape, no other text:
{{
  "doc_type": "<one of the allowed doc types>",
  "title": "<document title>",
  "assumptions": ["<assumption 1>", "..."],
  "steps": [
    {{"step_name": "<short name>", "description": "<what this step does>"}}
  ]
}}
"""


def _fallback_plan(request: str) -> AgentPlan:
    logger.warning("Using fallback plan for request: %s", request[:80])
    template_sections = get_template("generic")
    return AgentPlan(
        doc_type="generic",
        title="Generated Document",
        assumptions=[
            "Planner LLM call failed; used a generic document structure as a safe default."
        ],
        steps=[
            PlanStep(step_name=f"Write {s}", description=f"Draft the '{s}' section")
            for s in template_sections
        ],
    )


def create_plan(request: str) -> AgentPlan:
    system_prompt = _SYSTEM_PROMPT.format(doc_types=", ".join(known_doc_types()))
    user_prompt = f"User request:\n\"\"\"{request}\"\"\""

    try:
        raw: Dict[str, Any] = call_llm_json(system_prompt, user_prompt)
        doc_type = raw.get("doc_type", "generic")
        if doc_type not in known_doc_types():
            logger.info("Planner chose unknown doc_type '%s', falling back to generic", doc_type)
            doc_type = "generic"

        steps = [
            PlanStep(step_name=s.get("step_name", "Step"), description=s.get("description", ""))
            for s in raw.get("steps", [])
        ]
        if not steps:
            steps = [
                PlanStep(step_name=f"Write {s}", description=f"Draft the '{s}' section")
                for s in get_template(doc_type)
            ]

        return AgentPlan(
            doc_type=doc_type,
            title=raw.get("title", "Generated Document"),
            assumptions=raw.get("assumptions", []),
            steps=steps,
        )
    except LLMError as exc:
        logger.error("Planner LLM call failed: %s", exc)
        return _fallback_plan(request)
