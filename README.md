# Autonomous Document-Generation Agent

A Python AI agent that takes a natural-language request, autonomously plans
the steps needed, executes them, self-reviews the result, and returns a
polished Word (`.docx`) document via a FastAPI endpoint.

## Architecture

```
POST /agent {"request": "..."}
        │
        ▼
[1] Pydantic validation (models.AgentRequest)
        │
        ▼
[2] PLANNER (planner.py)            -- LLM call #1
    Decides: doc_type, title, assumptions, ordered task steps
        │
        ▼
[3] EXECUTOR (executor.py)          -- LLM call per section
    Fills in each section defined by the chosen doc_type's template
        │
        ▼
[4] REFLECTION (reflection.py)      -- LLM call #N+1  ** mandatory improvement **
    Re-reads the full draft against the original request, flags issues,
    revises only the sections that need it (bounded to one pass)
        │
        ▼
[5] DOC BUILDER (doc_builder.py)    -- no LLM, pure formatting
    Renders the final draft into a styled .docx with python-docx
        │
        ▼
Response: task_plan, assumptions, reflection_notes, file_path, download_url
```

Supporting modules:

- `llm_client.py` -- single point of contact with the LLM provider (Groq).
  Contains retry-with-backoff and a one-shot JSON "repair" call.
- `templates.py` -- fixed vocabulary of document types -> section lists, so
  the LLM picks/fills a structure instead of inventing layout from scratch.
- `models.py` -- all Pydantic schemas shared across the pipeline.

## Why this architecture

- **One LLM call per section, not one call per document.** Smaller, more
  constrained calls are far less likely to truncate, drift off-format, or
  produce malformed JSON, and a failure in one section degrades gracefully
  (see `executor._fallback_section`) instead of corrupting the whole run.
- **Fixed doc-type templates instead of free-form layout generation.**
  Faster, more consistent, and trivially renders into Word headings/sections.
  The LLM's job is classification + content generation, not layout design.

## Mandatory Engineering Improvement: Reflection / Self-Check

**What was implemented:** after the executor produces a full draft, a
dedicated reflection LLM call re-reads the entire draft alongside the
original user request and judges completeness, coherence, and whether any
section is vague/contradictory/missing. If issues are found, it returns
revised content for only the affected sections, which are merged back into
the draft before the `.docx` is built. The pass is bounded to a single
round (no revision loop), to keep latency predictable.

**Why this improvement:** the planner already provides multi-step planning,
and retry/fallback logic is included as a secondary hardening measure inside
`llm_client.py`. Of the remaining options, reflection was chosen because it
targets *output quality* directly -- the single biggest risk in a document-
generation agent is producing something well-formed but incomplete or
inconsistent with the request, especially on ambiguous inputs. It's also the
most demoable on camera: you can show a flawed first draft, then the
reflection notes explaining what was fixed and why.

**How it improves the agent:** it converts a single-pass pipeline into one
that catches its own mistakes before returning a result, which is the
difference between "an agent that executes a plan" and "an agent that
verifies its own work" -- directly relevant to the "autonomous decision-
making" criterion in the evaluation rubric.

*(Secondary hardening also present: `llm_client.call_llm_json` retries
transient failures with exponential backoff and performs a one-shot JSON
repair call if the model's output fails to parse -- see Debugging Insight
below.)*

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# edit .env and add your free Groq API key (https://console.groq.com/keys)
```

## Run

### 1) Backend (FastAPI)

```bash
cd D:\Swapnil\agent_project\agent_project
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### 2) Frontend (Next.js)

```bash
cd D:\Swapnil\agent_project\agent_project\ui
npm install
npm run dev
```

Open the UI at:

```text
http://localhost:3000
```

## Test Input 1 -- Standard business request

```bash
curl -X POST http://localhost:8000/agent \
  -H "Content-Type: application/json" \
  -d '{"request": "Create meeting minutes for a product sync between engineering and design teams"}'
```

Expected: `doc_type = "meeting_minutes"`, empty/short `assumptions`, a
6-section Word document (Meeting Details, Attendees, Agenda, Discussion
Points, Action Items, Next Steps).

## Test Input 2 -- Complex / ambiguous request

```bash
curl -X POST http://localhost:8000/agent \
  -H "Content-Type: application/json" \
  -d '{"request": "We need something for the client about our new feature, not sure what format, make it look professional"}'
```

Expected: the agent must infer a document type (typically
`business_proposal`), and `assumptions` will be non-empty, explicitly
stating what it inferred (audience, format) and why -- this is the key
evidence of autonomous decision-making under ambiguity.

## Offline pipeline test (no API key required)

`tests/test_pipeline_offline.py` monkeypatches the LLM layer with canned
responses for both test inputs above, so the full plan -> execute -> reflect
-> build-docx wiring can be verified without live API access:

```bash
python -m pytest tests/test_pipeline_offline.py -v
# or simply:
python tests/test_pipeline_offline.py
```

## API Reference

`GET /health` -- liveness check.

`POST /agent`

- Request: `{"request": "<natural language request>"}`
- Response:

```json
{
  "status": "success",
  "doc_type": "meeting_minutes",
  "assumptions": [],
  "task_plan": ["Identify meeting details: ...", "..."],
  "reflection_notes": "Reflection passed: no issues found.",
  "file_path": "/abs/path/to/output/meeting_minutes_20260709_120000.docx",
  "download_url": "/agent/download/meeting_minutes_20260709_120000.docx",
  "message": "Generated a meeting minutes document with 6 sections."
}
```

`GET /agent/download/{filename}` -- downloads a previously generated `.docx`.