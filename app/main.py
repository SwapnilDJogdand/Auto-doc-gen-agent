"""
FastAPI entrypoint for the package-based project structure.
"""
from __future__ import annotations

import logging
import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse

from app.agents.executor import execute_plan
from app.agents.planner import create_plan
from app.agents.reflection import reflect_and_revise
from app.documents.doc_builder import build_docx
from app.llm.llm_client import LLMError
from app.models.models import AgentRequest, AgentResponse

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
)
logger = logging.getLogger("agent.main")

app = FastAPI(
    title="Autonomous Document-Generation Agent",
    description="Accepts a natural language request, plans the document, executes it, reflects on it, and returns a polished Word document.",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/agent", response_model=AgentResponse)
def run_agent(payload: AgentRequest) -> AgentResponse:
    request_text = payload.request
    logger.info("Received request: %s", request_text[:120])

    try:
        plan = create_plan(request_text)
    except LLMError as exc:
        logger.error("Planning failed entirely: %s", exc)
        raise HTTPException(status_code=502, detail=f"LLM provider unavailable: {exc}")

    logger.info(
        "Plan created -> doc_type=%s, %d steps, %d assumptions",
        plan.doc_type, len(plan.steps), len(plan.assumptions),
    )

    draft = execute_plan(plan, request_text)
    logger.info("Executed %d sections", len(draft.sections))

    final_draft, reflection_notes = reflect_and_revise(draft, request_text)

    filepath = build_docx(final_draft)
    filename = os.path.basename(filepath)
    logger.info("Document written to %s", filepath)

    return AgentResponse(
        status="success",
        doc_type=plan.doc_type,
        assumptions=plan.assumptions,
        task_plan=[f"{s.step_name}: {s.description}" for s in plan.steps],
        reflection_notes=reflection_notes,
        file_path=filepath,
        download_url=f"/agent/download/{filename}",
        message=(
            f"Generated a {plan.doc_type.replace('_', ' ')} document with "
            f"{len(final_draft.sections)} sections."
        ),
    )


@app.get("/agent/download/{filename}")
def download_document(filename: str) -> FileResponse:
    filepath = os.path.join(os.path.dirname(os.path.dirname(__file__)), "output", filename)
    if not os.path.isfile(filepath):
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(
        filepath,
        media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        filename=filename,
    )
