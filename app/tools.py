"""Tool functions the agent may call, plus the schemas Claude sees."""

import json
from datetime import UTC, datetime

from app.config import DRAFTS_FILE, STATUS_FILE, TICKETS_FILE

MAX_SEARCH_RESULTS = 10  # keeps tool results (= input tokens) bounded


def search_tickets(query: str) -> list[dict]:
    """Return tickets whose title, description or service contains the query (case-insensitive)."""
    q = query.strip().lower()
    if len(q) < 3:
        raise ValueError("query must have at least 3 characters")
    tickets = json.loads(TICKETS_FILE.read_text())
    matches = [
        t
        for t in tickets
        if q in t["title"].lower() or q in t["description"].lower() or q in t["service"]
    ]
    return matches[:MAX_SEARCH_RESULTS]


def get_service_status(service: str) -> dict:
    """Return the current status of one service from the mock status source."""
    statuses = json.loads(STATUS_FILE.read_text())
    entry = statuses.get(service.lower(), {"status": "unknown", "since": None, "note": None})
    return {"service": service, **entry}


def draft_ticket(title: str, description: str, service: str, priority: str) -> dict:
    """Save a new ticket draft. Write action: only called after human confirmation."""
    drafts = json.loads(DRAFTS_FILE.read_text()) if DRAFTS_FILE.exists() else []
    draft = {
        "id": f"DRAFT-{len(drafts) + 1:03d}",
        "created": datetime.now(UTC).isoformat(timespec="seconds"),
        "service": service,
        "priority": priority,
        "status": "draft",
        "title": title,
        "description": description,
    }
    drafts.append(draft)
    DRAFTS_FILE.write_text(json.dumps(drafts, indent=2))
    return draft


def _schema(name: str, description: str, properties: dict) -> dict:
    return {
        "name": name,
        "description": description,
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": properties,
            "required": list(properties),
            "additionalProperties": False,
        },
    }


TOOL_SCHEMAS = [
    _schema(
        "search_tickets",
        "Search past IT incident tickets by a single keyword "
        "(e.g. 'vpn', 'backup', 'spooler'). "
        "Returns matching tickets including status and resolution. "
        "Call it again with a different keyword if nothing matches.",
        {"query": {"type": "string", "description": "One keyword, at least 3 characters."}},
    ),
    _schema(
        "get_service_status",
        "Get the live status of one service: operational, degraded, maintenance or unknown. "
        "Known services: vpn-gateway, mail-relay, sso, print-server, backup-job, hr-portal, wiki.",
        {"service": {"type": "string", "description": "Service name, e.g. 'sso'."}},
    ),
    _schema(
        "draft_ticket",
        "Create a draft incident ticket. Use only when the user asks for a ticket. "
        "A human must approve the draft before it is saved.",
        {
            "title": {"type": "string", "description": "Short summary of the issue."},
            "description": {"type": "string", "description": "What happened, who is affected."},
            "service": {"type": "string", "description": "Affected service name."},
            "priority": {"type": "string", "enum": ["low", "medium", "high", "critical"]},
        },
    ),
]

# Name -> function. The guardrails decide which of these may actually run.
TOOLS = {
    "search_tickets": search_tickets,
    "get_service_status": get_service_status,
    "draft_ticket": draft_ticket,
}
