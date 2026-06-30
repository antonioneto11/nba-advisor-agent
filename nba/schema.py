"""Data model for the Next Best Action agent.

Three layers, deliberately separated:
  - ModelOutput  : the raw, *untrusted* proposal from the model (mock or live).
  - SurfacedItem : what the agent decides to show the advisor, after controls.
  - AgentResult  : the full, auditable result for one transcript.

The separation is the whole point: the model proposes, the agent's controls
(grounding, speaker-attribution, confidence, entity resolution) decide whether
a proposal is allowed to remain a confident *action* or must be downgraded to
a *question*. Fabrication is caught here, not trusted away.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class ActionType(str, Enum):
    OPEN_529 = "open_529"
    REBALANCE_FLAG = "rebalance_flag"
    ROLLOVER_FLAG = "rollover_flag"
    FOLLOW_UP = "follow_up"


class Band(str, Enum):
    """Confidence as discrete bands (per PRD build decision)."""

    HIGH = "high"
    LOW = "low"
    QUESTION = "question"


class State(str, Enum):
    ACTION = "action"      # confident enough to pre-fill, waiting on one click
    QUESTION = "question"  # raised to the advisor to confirm; never auto-anything


# ---------------------------------------------------------------------------
# Untrusted model output
# ---------------------------------------------------------------------------

@dataclass
class Proposal:
    """A single follow-up the model proposes. UNTRUSTED until the agent checks it."""

    type: ActionType
    summary: str
    span_quote: str            # the verbatim line the model claims justifies this
    speaker: str               # who the model *claims* said it ("CLIENT" / "ADVISOR")
    confidence: Band
    entity: str | None = None  # a record the action depends on, if any


@dataclass
class RecapClaim:
    """A factual statement in the recap email, with the span that backs it."""

    text: str
    span_quote: str


@dataclass
class ModelOutput:
    recap_email: str
    recap_claims: list[RecapClaim]
    proposals: list[Proposal]


# ---------------------------------------------------------------------------
# Trusted agent output
# ---------------------------------------------------------------------------

@dataclass
class SurfacedItem:
    type: ActionType
    summary: str
    state: State
    confidence: Band
    span_quote: str | None         # None == no grounding survived; this is a question
    speaker: str | None            # actual speaker, verified against the transcript
    entity: str | None
    entity_resolved: bool
    notes: list[str] = field(default_factory=list)  # why a control fired (audit trail)


@dataclass
class AgentResult:
    transcript_id: str
    recap_email: str
    recap_claims: list[RecapClaim]          # only spans that verified
    dropped_recap_claims: list[RecapClaim]  # unsupported claims the agent refused
    items: list[SurfacedItem]
