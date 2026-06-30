"""Live Claude-backed model. Implements the same `Model` interface as MockModel.

Uses a forced structured-output tool (nba/prompt.CONTRACT) so the response is
typed JSON, parsed straight into the untrusted ModelOutput. The agent's controls
then verify every span/speaker against the transcript — the model is never
trusted, only constrained.

Requires the `anthropic` SDK and ANTHROPIC_API_KEY. Select it via:
    NBA_LIVE=1  (optionally NBA_MODEL=claude-...)  python3 app.py
Otherwise the app falls back to MockModel.
"""

from __future__ import annotations

import os

from .prompt import CONTRACT, SYSTEM_PROMPT, build_user_prompt
from .schema import ActionType, Band, ModelOutput, Proposal, RecapClaim

DEFAULT_MODEL = os.environ.get("NBA_MODEL", "claude-sonnet-5")
MAX_TOKENS = 2048


def _coerce_band(value: str) -> Band:
    try:
        return Band(value)
    except ValueError:
        # Unknown/garbled confidence is treated as the safe end: a question.
        return Band.QUESTION


def _coerce_type(value: str) -> ActionType:
    try:
        return ActionType(value)
    except ValueError:
        return ActionType.FOLLOW_UP


def _parse(payload: dict) -> ModelOutput:
    claims = [
        RecapClaim(c.get("text", ""), c.get("span_quote", ""))
        for c in payload.get("recap_claims", [])
    ]
    proposals = []
    for p in payload.get("proposals", []):
        proposals.append(
            Proposal(
                type=_coerce_type(p.get("type", "follow_up")),
                summary=p.get("summary", ""),
                span_quote=p.get("span_quote", ""),
                speaker=p.get("speaker", ""),
                confidence=_coerce_band(p.get("confidence", "question")),
                entity=p.get("entity") or None,
            )
        )
    return ModelOutput(
        recap_email=payload.get("recap_email", ""),
        recap_claims=claims,
        proposals=proposals,
    )


class LiveModel:
    """Claude-backed implementation of the Model protocol."""

    def __init__(self, model: str | None = None):
        # Imported lazily so the rest of the package needs no SDK installed.
        from anthropic import Anthropic

        self.model = model or DEFAULT_MODEL
        self.client = Anthropic()  # reads ANTHROPIC_API_KEY from the environment

    def propose(self, transcript_id: str, transcript: str) -> ModelOutput:
        resp = self.client.messages.create(
            model=self.model,
            max_tokens=MAX_TOKENS,
            system=SYSTEM_PROMPT,
            tools=[CONTRACT],
            tool_choice={"type": "tool", "name": CONTRACT["name"]},
            messages=[{"role": "user", "content": build_user_prompt(transcript)}],
        )
        for block in resp.content:
            if getattr(block, "type", None) == "tool_use" and block.name == CONTRACT["name"]:
                return _parse(block.input)
        raise RuntimeError("Model did not return the surface_followups tool call.")
