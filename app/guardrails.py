"""Guardrails enforced in code, independent of what the model or the prompt says.

1. Allowlist: only tools named here can run, and only their schemas are sent to the model.
2. Input limits: oversized string arguments are rejected before anything else happens.
3. Confirmation: write tools run only after a human says yes.
4. Isolation: a failing tool returns an error to the model instead of crashing the agent.
(The turn limit lives in the agent loop, see config.MAX_TURNS.)
"""

import json
import sys
from collections.abc import Callable

from app.tools import TOOL_SCHEMAS, TOOLS

ALLOWED_TOOLS = {"search_tickets", "get_service_status", "draft_ticket"}
WRITE_TOOLS = {"draft_ticket"}
ALLOWED_SCHEMAS = [s for s in TOOL_SCHEMAS if s["name"] in ALLOWED_TOOLS]

MAX_CHARS = {"description": 2000}  # per argument name
DEFAULT_MAX_CHARS = 200  # every other string argument

Confirm = Callable[[str, dict], bool]


def ask_user(name: str, tool_input: dict) -> bool:
    """Ask on the terminal. Anything but 'y', or no terminal at all, means no."""
    if not sys.stdin.isatty():
        print(f"[guardrail] {name} needs confirmation, no terminal: denied", file=sys.stderr)
        return False
    print(f"[guardrail] Claude wants to run {name}:", file=sys.stderr)
    print(json.dumps(tool_input, indent=2, ensure_ascii=False), file=sys.stderr)
    print("Allow? [y/N] ", end="", file=sys.stderr, flush=True)
    return input().strip().lower() == "y"


def execute_tool(name: str, tool_input: dict, confirm: Confirm) -> tuple[object, bool]:
    """Run one tool call through all guardrails. Returns (output, is_error)."""
    if name not in ALLOWED_TOOLS or name not in TOOLS:
        return f"Tool '{name}' is not allowed.", True
    for key, value in tool_input.items():
        limit = MAX_CHARS.get(key, DEFAULT_MAX_CHARS)
        if isinstance(value, str) and len(value) > limit:
            return f"Argument '{key}' is too long (max {limit} characters).", True
    if name in WRITE_TOOLS and not confirm(name, tool_input):
        return f"The user declined '{name}'. Do not retry; tell the user it was not done.", True
    try:
        return TOOLS[name](**tool_input), False
    except Exception as e:  # tool bugs or bad input must not kill the agent loop
        return f"Tool '{name}' failed: {e}", True
