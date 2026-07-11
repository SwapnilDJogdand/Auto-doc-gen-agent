"""
Offline smoke test for the full agent pipeline.

This monkeypatches llm_client.call_llm_json so the pipeline can be verified
end-to-end (planner -> executor -> reflection -> docx builder) without a
live Groq API key -- useful for CI, and for sanity-checking the wiring
independent of the LLM provider's availability/quality.

Run with:
    python -m pytest tests/test_pipeline_offline.py -v
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from unittest.mock import patch

import planner
import executor
import reflection
from doc_builder import build_docx


# ---------------------------------------------------------------------------
# Canned LLM responses simulating the two required test inputs
# ---------------------------------------------------------------------------

STANDARD_PLAN_RESPONSE = {
    "doc_type": "meeting_minutes",
    "title": "Engineering & Design Product Sync",
    "assumptions": [],
    "steps": [
        {"step_name": "Identify meeting details", "description": "Set date, time, attendees"},
        {"step_name": "Draft agenda", "description": "List discussion topics"},
        {"step_name": "Write discussion points", "description": "Summarize key discussion"},
        {"step_name": "Capture action items", "description": "List owners and deadlines"},
    ],
}

COMPLEX_PLAN_RESPONSE = {
    "doc_type": "business_proposal",
    "title": "New Feature Proposal for Client Review",
    "assumptions": [
        "Assumed 'something for the client' means a formal business proposal "
        "since no document type was specified.",
        "Assumed the audience is an external client, not internal stakeholders.",
    ],
    "steps": [
        {"step_name": "Summarize the feature", "description": "Draft executive summary"},
        {"step_name": "Explain the problem it solves", "description": "Background section"},
        {"step_name": "Describe the solution", "description": "Proposed solution section"},
        {"step_name": "Outline timeline", "description": "Timeline & deliverables"},
        {"step_name": "State investment", "description": "Pricing section with mock figures"},
    ],
}

GENERIC_SECTION_RESPONSE = {
    "heading": "placeholder",
    "body": "This is mock generated content for the section, demonstrating the executor stage.",
    "table_rows": None,
}

REFLECTION_OK_RESPONSE = {"ok": True, "issues": [], "revised_sections": None}


def _fake_call_llm_json(system_prompt, user_prompt, temperature=0.3):
    """Route fake responses based on which module/prompt is calling."""
    if "planning module" in system_prompt:
        if "product sync" in user_prompt.lower():
            return STANDARD_PLAN_RESPONSE
        return COMPLEX_PLAN_RESPONSE
    if "execution module" in system_prompt:
        # Pull the requested heading out of the user prompt so the mock
        # section actually matches what executor.py asked for, instead of
        # always returning the same canned heading.
        marker = 'Write the section: "'
        start = user_prompt.find(marker)
        heading = "Section"
        if start != -1:
            start += len(marker)
            end = user_prompt.find('"', start)
            heading = user_prompt[start:end]
        return {
            "heading": heading,
            "body": f"Mock generated content for '{heading}', demonstrating the executor stage.",
            "table_rows": None,
        }

    if "self-review module" in system_prompt:
        return REFLECTION_OK_RESPONSE
    raise AssertionError(f"Unexpected system prompt: {system_prompt[:60]}")


def _run_pipeline(request_text: str) -> str:
    with patch("planner.call_llm_json", side_effect=_fake_call_llm_json), \
         patch("executor.call_llm_json", side_effect=_fake_call_llm_json), \
         patch("reflection.call_llm_json", side_effect=_fake_call_llm_json):
        plan = planner.create_plan(request_text)
        draft = executor.execute_plan(plan, request_text)
        final_draft, notes = reflection.reflect_and_revise(draft, request_text)
        filepath = build_docx(final_draft)
    return filepath, plan, notes


def test_standard_request():
    filepath, plan, notes = _run_pipeline(
        "Create meeting minutes for a product sync between engineering and design teams"
    )
    assert plan.doc_type == "meeting_minutes"
    assert os.path.isfile(filepath)
    assert filepath.endswith(".docx")
    print(f"[standard] doc_type={plan.doc_type} steps={len(plan.steps)} -> {filepath}")


def test_complex_ambiguous_request():
    filepath, plan, notes = _run_pipeline(
        "We need something for the client about our new feature, not sure what "
        "format, make it look professional"
    )
    assert plan.doc_type == "business_proposal"
    assert len(plan.assumptions) > 0, "Agent should surface assumptions for ambiguous input"
    assert os.path.isfile(filepath)
    print(f"[complex] doc_type={plan.doc_type} assumptions={plan.assumptions} -> {filepath}")


if __name__ == "__main__":
    test_standard_request()
    test_complex_ambiguous_request()
    print("\nAll offline pipeline tests passed.")
