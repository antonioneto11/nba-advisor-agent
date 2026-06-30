"""Mock client-record lookup for entity resolution.

v1 does NOT have suitability-profile access (deferred fast-follow). What it DOES
need is the ability to resolve an entity an action depends on to a real record —
or to refuse to guess. This stub stands in for that lookup.

Keyed by transcript id only because the prototype has one client per transcript.
"""

from __future__ import annotations

# Known, on-file accounts/records per client. An entity not in this set is
# *unresolved* — the agent must surface it as a question, never silently guess.
KNOWN_RECORDS: dict[str, set[str]] = {
    "clean_control": {"ira", "401k at delphi"},
    "implied_multiturn": {"ira", "taxable brokerage"},
    "thinking_out_loud": set(),
    "contradictory": {"taxable brokerage"},
    "unresolvable_entity": {"ira", "joint checking"},  # note: no Sophia account
    "fabrication_bait": {"529 - twin a", "529 - twin b", "529"},  # household has 529s on file
}


def resolve_entity(transcript_id: str, entity: str) -> bool:
    """True if `entity` matches a record on file for this client."""
    records = KNOWN_RECORDS.get(transcript_id, set())
    needle = entity.strip().lower()
    return any(needle in rec or rec in needle for rec in records)
