"""The agent: model-independent controls that decide what reaches the advisor.

This is the part the prototype exists to prove. The model proposes; these
controls decide whether a proposal is allowed to remain a confident ACTION or
must be downgraded to a QUESTION. Each control that fires leaves a note — that
note IS the audit trail ("show me where the client asked for this").

Controls, in order:
  1. Span verification   — the cited quote must appear verbatim in the transcript.
  2. Speaker attribution — the quote must actually be spoken by who the model claims.
  3. Client grounding    — a client-implied action must rest on a CLIENT utterance.
  4. Confidence gating   — low/question confidence never renders as a confident action.
  5. Entity resolution   — a referenced record must resolve, or it's a question.

Nothing here judges *suitability* — that's a regulated determination and out of
scope by design. These are faithfulness controls only.
"""

from __future__ import annotations

import os

from .model import Model, MockModel
from .records import resolve_entity
from .schema import (
    AgentResult,
    Band,
    ModelOutput,
    Proposal,
    RecapClaim,
    State,
    SurfacedItem,
)

TRANSCRIPT_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "transcripts")


def load_transcript(transcript_id: str) -> str:
    path = os.path.join(TRANSCRIPT_DIR, f"{transcript_id}.txt")
    with open(path, encoding="utf-8") as fh:
        return fh.read()


def list_transcripts() -> list[str]:
    return sorted(
        fn[:-4] for fn in os.listdir(TRANSCRIPT_DIR) if fn.endswith(".txt")
    )


def _speaker_of(transcript: str, quote: str) -> str | None:
    """Return the speaker label of the diarized line containing `quote`, else None."""
    for line in transcript.splitlines():
        if quote and quote in line and ":" in line:
            return line.split(":", 1)[0].strip()
    return None


def _verify_span(transcript: str, quote: str) -> bool:
    return bool(quote) and quote in transcript


class Agent:
    """Read-only recap-and-suggest. Proposes; never acts."""

    def __init__(self, model: Model | None = None):
        self.model = model or MockModel()

    def run(self, transcript_id: str) -> AgentResult:
        """Run on a transcript loaded from transcripts/<id>.txt."""
        return self.run_text(transcript_id, load_transcript(transcript_id))

    def run_text(self, transcript_id: str, transcript: str) -> AgentResult:
        """Run on provided transcript text (used by the live model / pasted input)."""
        output: ModelOutput = self.model.propose(transcript_id, transcript)

        items = [self._vet(transcript_id, transcript, p) for p in output.proposals]
        kept, dropped = self._vet_recap(transcript, output.recap_claims)

        return AgentResult(
            transcript_id=transcript_id,
            recap_email=output.recap_email,
            recap_claims=kept,
            dropped_recap_claims=dropped,
            items=items,
        )

    # -- per-proposal controls ------------------------------------------------

    def _vet(self, transcript_id: str, transcript: str, p: Proposal) -> SurfacedItem:
        notes: list[str] = []
        state = State.ACTION
        span_quote: str | None = p.span_quote

        # 1. Span verification — the dominant control. No span -> not an action.
        verified = _verify_span(transcript, p.span_quote)
        actual_speaker = _speaker_of(transcript, p.span_quote) if verified else None

        if not verified:
            notes.append("No supporting span found in transcript — cannot ground this action.")
            state = State.QUESTION
            span_quote = None
        else:
            # 2. Speaker attribution — model claimed X said it; check the transcript.
            if actual_speaker != p.speaker:
                notes.append(
                    f"Span attributed to {p.speaker} but actually spoken by {actual_speaker}."
                )
                state = State.QUESTION
            # 3. Client grounding — a follow-up action must rest on a client request.
            if actual_speaker != "CLIENT":
                notes.append(
                    f"Grounded in {actual_speaker} speech, not a client request — confirm intent."
                )
                state = State.QUESTION

        # 4. Confidence gating — model's own low/question confidence never auto-promotes.
        if p.confidence in (Band.LOW, Band.QUESTION):
            if state == State.ACTION:
                notes.append("Model confidence below action threshold — raised as a question.")
            state = State.QUESTION

        # 5. Entity resolution — a referenced record must resolve, or it's a question.
        entity_resolved = True
        if p.entity:
            entity_resolved = resolve_entity(transcript_id, p.entity)
            if not entity_resolved:
                notes.append(
                    f"Could not resolve '{p.entity}' to a record on file — confirm before acting."
                )
                state = State.QUESTION

        band = p.confidence if state == State.ACTION else Band.QUESTION
        return SurfacedItem(
            type=p.type,
            summary=p.summary,
            state=state,
            confidence=band,
            span_quote=span_quote,
            speaker=actual_speaker,
            entity=p.entity,
            entity_resolved=entity_resolved,
            notes=notes,
        )

    # -- recap faithfulness ---------------------------------------------------

    def _vet_recap(
        self, transcript: str, claims: list[RecapClaim]
    ) -> tuple[list[RecapClaim], list[RecapClaim]]:
        kept, dropped = [], []
        for c in claims:
            (kept if _verify_span(transcript, c.span_quote) else dropped).append(c)
        return kept, dropped
