"""Central settings. No secrets here: the Anthropic client reads credentials itself
(`ant auth login` locally, Workload Identity Federation in CI/Azure)."""

import os
from pathlib import Path

# Haiku for dev, evals and CI. Set OPS_MODEL=claude-sonnet-5-5 only for the final demo.
MODEL = os.environ.get("OPS_MODEL", "claude-haiku-5-5")
MAX_TOKENS = 4096
MAX_TURNS = 5  # hard cap on agent loop iterations per request

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
TICKETS_FILE = DATA_DIR / "tickets.json"
