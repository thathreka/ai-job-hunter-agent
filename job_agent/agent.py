"""The agent: gives Claude the tools and lets it decide which ones to call, step by step."""

from __future__ import annotations

import os
from typing import Callable

import anthropic
from anthropic import beta_tool

from job_agent.tools import ALL_TOOLS

DEFAULT_MODEL = "claude-opus-5-6"

SYSTEM_PROMPT = """You are a job-hunting assistant for a fresher in India.

How to work:
1. Read the user's profile first with read_my_profile.
2. Search with search_remote_jobs. Try a few different keywords that match the roles in the profile.
3. Score each job from 0 to 100 against the profile. Freshers cannot meet "3+ years" requirements, so score those low.
   Never pick sales, calling, customer-support or other speaking-heavy roles, even if the search returns them.
4. Save only jobs that score 60 or more with save_job_to_tracker.
5. If asked for cover letters, write short, honest ones (under 200 words) that use only facts from the profile,
   then save each with save_cover_letter. Never invent experience the user does not have.
6. Finish with a short summary: the jobs you saved, their scores, and what to do next.
"""

DEFAULT_GOAL = (
    "Find remote jobs that fit my profile. Save the best ones to my tracker "
    "and write cover letters for the top 2."
)


def run_agent(goal: str = DEFAULT_GOAL, on_step: Callable[[str], None] = print) -> str:
    """Run the agent until it finishes. Calls on_step with a line for each action. Returns the final summary."""
    client = anthropic.Anthropic()
    model = os.environ.get("CLAUDE_MODEL", DEFAULT_MODEL)

    runner = client.beta.messages.tool_runner(
        model=model,
        max_tokens=16000,
        max_iterations=20,
        system=SYSTEM_PROMPT,
        tools=[beta_tool(tool) for tool in ALL_TOOLS],
        messages=[{"role": "user", "content": goal}],
        output_config={"effort": "medium"},
        # If a request is ever declined by a safety check, retry on a suitable fallback model.
        betas=["server-side-fallback-2026-07-01"],
        fallbacks="default",
        # Fallbacks only work reliably when the full conversation is sent each turn.
        thread=False,
    )

    final_message = None
    for message in runner:
        final_message = message
        for block in message.content:
            if block.type == "tool_use":
                on_step(f"🔧 {block.name}({_short(block.input)})")

    if final_message is None:
        return "The agent did not run."
    if final_message.stop_reason == "refusal":
        return "The request was declined. Try rewording your goal."
    if final_message.stop_reason == "max_tokens":
        on_step("⚠️ The answer was cut off because it hit the length limit.")

    text = "".join(block.text for block in final_message.content if block.type == "text")
    return text.strip() or "Done. Check the output folder."


def _short(tool_input: dict) -> str:
    """Show tool inputs on one line, cutting long values like cover letters."""
    parts = []
    for key, value in tool_input.items():
        value = str(value)
        parts.append(f"{key}={value[:40] + '…' if len(value) > 40 else value!r}")
    return ", ".join(parts)
