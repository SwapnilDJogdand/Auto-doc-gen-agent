"""
Pre-defined section templates per document type.
"""

from typing import Dict, List

DOCUMENT_TEMPLATES: Dict[str, List[str]] = {
    "meeting_minutes": [
        "Meeting Details",
        "Attendees",
        "Agenda",
        "Discussion Points",
        "Action Items",
        "Next Steps",
    ],
    "project_plan": [
        "Objective",
        "Scope",
        "Milestones & Timeline",
        "Resources & Roles",
        "Risks & Mitigations",
        "Success Criteria",
    ],
    "business_proposal": [
        "Executive Summary",
        "Background & Problem Statement",
        "Proposed Solution",
        "Timeline & Deliverables",
        "Investment & Pricing",
        "Next Steps",
    ],
    "business_report": [
        "Executive Summary",
        "Background",
        "Key Findings",
        "Analysis",
        "Recommendations",
        "Conclusion",
    ],
    "technical_design": [
        "Overview",
        "Goals & Non-Goals",
        "Architecture",
        "Detailed Design",
        "Alternatives Considered",
        "Risks & Open Questions",
    ],
    "sop": [
        "Purpose",
        "Scope",
        "Roles & Responsibilities",
        "Procedure Steps",
        "Exceptions & Escalation",
        "Revision History",
    ],
    "product_specification": [
        "Overview",
        "Problem Statement",
        "Requirements",
        "Feature Details",
        "Acceptance Criteria",
        "Out of Scope",
    ],
    "generic": [
        "Overview",
        "Key Points",
        "Details",
        "Recommendations",
        "Conclusion",
    ],
}


def get_template(doc_type: str) -> List[str]:
    return DOCUMENT_TEMPLATES.get(doc_type, DOCUMENT_TEMPLATES["generic"])


def known_doc_types() -> List[str]:
    return list(DOCUMENT_TEMPLATES.keys())
