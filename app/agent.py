"""CLI agent for IT operations questions.

Usage: uv run python -m app.agent "<question>"
"""

import json
import sys

import anthropic

from app.config import MAX_TOKENS, MAX_TURNS, MODEL
from app.tools import TOOL_SCHEMAS, TOOLS

SYSTEM_PROMPT = (
    "You are an IT operations assistant. Answer questions using the ticket history "
    "available through your tools. Cite the ticket IDs you rely on. "
    "If the tools return nothing relevant, say so instead of guessing."
)


def run(question: str) -> str:
    client = anthropic.Anthropic()  # credentials from `ant auth login`, no key in code
    messages = [{"role": "user", "content": question}]

    for turn in range(1, MAX_TURNS + 1):
        response = client.messages.create(
            model=MODEL,
            max_tokens=MAX_TOKENS,
            system=SYSTEM_PROMPT,
            tools=TOOL_SCHEMAS,
            messages=messages,
        )
        usage = response.usage
        print(
            f"[turn {turn}] stop={response.stop_reason} "
            f"tokens in={usage.input_tokens} out={usage.output_tokens}",
            file=sys.stderr,
        )

        if response.stop_reason == "refusal":
            return "The model declined this request."
        if response.stop_reason != "tool_use":
            return "".join(block.text for block in response.content if block.type == "text")

        messages.append({"role": "assistant", "content": response.content})

        results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            print(f"[turn {turn}] tool={block.name} input={block.input}", file=sys.stderr)
            if block.name in TOOLS:
                output, is_error = TOOLS[block.name](**block.input), False
            else:
                output, is_error = f"Unknown tool: {block.name}", True
            results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": json.dumps(output),
                    "is_error": is_error,
                }
            )
        messages.append({"role": "user", "content": results})

    return f"Stopped: reached the limit of {MAX_TURNS} turns without a final answer."


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit('Usage: uv run python -m app.agent "<question>"')
    print(run(sys.argv[1]))
