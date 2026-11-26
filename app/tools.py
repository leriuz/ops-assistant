"""Tool functions the agent may call, plus the schemas Claude sees."""

import json

from app.config import TICKETS_FILE


def search_tickets(query: str) -> list[dict]:
    """Return tickets whose title, description or service contains the query (case-insensitive)."""
    tickets = json.loads(TICKETS_FILE.read_text())
    q = query.lower()
    return [
        t
        for t in tickets
        if q in t["title"].lower() or q in t["description"].lower() or q in t["service"]
    ]


TOOL_SCHEMAS = [
    {
        "name": "search_tickets",
        "description": (
            "Search past IT incident tickets by a single keyword "
            "(e.g. 'vpn', 'backup', 'spooler'). "
            "Returns matching tickets including status and resolution. "
            "Call it again with a different keyword if nothing matches."
        ),
        "strict": True,
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "One keyword to search for."}
            },
            "required": ["query"],
            "additionalProperties": False,
        },
    }
]

# Name -> function. Only tools listed here can ever be executed.
TOOLS = {"search_tickets": search_tickets}
