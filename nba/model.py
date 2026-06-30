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

from typing import Protocol

from .fixtures import MOCK_OUTPUTS
from .schema import ModelOutput


class Model(Protocol):
    def propose(self, transcript_id: str, transcript: str) -> ModelOutput:
        ...


class MockModel:
    """Replays fixtures keyed by transcript id. Swap for a live model later."""

    def propose(self, transcript_id: str, transcript: str) -> ModelOutput:
        if transcript_id not in MOCK_OUTPUTS:
            raise KeyError(f"No mock output authored for transcript '{transcript_id}'")
        return MOCK_OUTPUTS[transcript_id]
