"""The model boundary.

`Model` is the interface the agent depends on. `MockModel` returns hand-authored
proposals (no API key, no network) so the eval harness and demo run anywhere —
this proves the *harness and controls*, not the model. A live Claude-backed
implementation drops in behind the same `propose()` signature later.

The mock deliberately emits realistic *and* adversarial output — including a
hallucinated span and a misattributed speaker — so the agent's controls have
something real to catch.
"""

from __future__ import annotations

import os
from typing import Protocol

from .fixtures import MOCK_OUTPUTS
from .schema import ModelOutput


class Model(Protocol):
    def propose(self, transcript_id: str, transcript: str) -> ModelOutput:
        ...


class MockModel:
    """Replays fixtures keyed by transcript id. Default — keeps eval/tests offline."""

    def propose(self, transcript_id: str, transcript: str) -> ModelOutput:
        if transcript_id not in MOCK_OUTPUTS:
            raise KeyError(f"No mock output authored for transcript '{transcript_id}'")
        return MOCK_OUTPUTS[transcript_id]


def make_model(live: bool | None = None) -> Model:
    """Select the model. Live requires NBA_LIVE=1 (or live=True) and an API key.

    Falls back to MockModel — and says so — when live is requested but the key
    or SDK is missing, so the demo never hard-crashes on a missing credential.
    """
    if live is None:
        live = os.environ.get("NBA_LIVE", "").lower() in ("1", "true", "yes")
    if not live:
        return MockModel()
    if not os.environ.get("ANTHROPIC_API_KEY"):
        print("[nba] NBA_LIVE set but ANTHROPIC_API_KEY missing — using MockModel.")
        return MockModel()
    try:
        from .live_model import LiveModel

        return LiveModel()
    except Exception as exc:  # SDK missing, etc.
        print(f"[nba] Could not start LiveModel ({exc}) — using MockModel.")
        return MockModel()
