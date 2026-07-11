"""
Pydantic data models for the Autonomous Agent.
"""
from __future__ import annotations

from typing import List, Optional
from pydantic import BaseModel, Field, field_validator


class AgentRequest(BaseModel):
    request: str = Field(..., description="Natural language request from the user")

    @field_validator("request")
    @classmethod
    def request_must_be_meaningful(cls, v: str) -> str:
        v = v.strip()
        if len(v) < 8:
            raise ValueError("request is too short to plan against (min 8 characters)")
        return v


class AgentResponse(BaseModel):
    status: str
    doc_type: str
    assumptions: List[str]
    task_plan: List[str]
    reflection_notes: Optional[str] = None
    file_path: str
    download_url: str
    message: str


class PlanStep(BaseModel):
    step_name: str
    description: str


class AgentPlan(BaseModel):
    doc_type: str
    title: str
    assumptions: List[str] = Field(default_factory=list)
    steps: List[PlanStep]


class SectionContent(BaseModel):
    heading: str
    body: str
    table_rows: Optional[List[List[str]]] = None


class DraftDocument(BaseModel):
    doc_type: str
    title: str
    sections: List[SectionContent]


class ReflectionResult(BaseModel):
    ok: bool
    issues: List[str] = Field(default_factory=list)
    revised_sections: Optional[List[SectionContent]] = None
