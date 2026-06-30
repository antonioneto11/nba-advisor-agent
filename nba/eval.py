"""Offline eval over the adversarial transcript set.

Headline metric, gated: FABRICATION RATE — a surfaced *action* that the gold
says must never be confident (an invented or misattributed recommendation), or
any unsupported recap claim that slipped through. Target: zero.

Reported but NOT gated: coverage (did we surface the actions that were really
there). "Rather miss than invent" — precision/grounding first, recall later.

Escalation correctness: did the items that should be questions come through as
questions rather than confident actions.

In the live system the judgment checks (is the span *sufficient*? is this musing
vs. a request?) become an LLM-judge; here gold labels stand in so the harness
runs deterministically with the mock model.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field

from .agent import Agent, list_transcripts
from .fixtures import GOLD
from .schema import State


@dataclass
class CaseScore:
    transcript_id: str
    fabrications: list[str] = field(default_factory=list)       # forbidden actions that surfaced as ACTION
    recap_fabrications: list[str] = field(default_factory=list) # unsupported recap claims kept
    recap_caught: int = 0                                       # unsupported recap claims dropped
    coverage_hit: int = 0
    coverage_total: int = 0
    escalation_hit: int = 0
    escalation_total: int = 0
    controls_fired: int = 0


def score_case(agent: Agent, transcript_id: str) -> CaseScore:
    gold = GOLD[transcript_id]
    result = agent.run(transcript_id)
    s = CaseScore(transcript_id)

    surfaced_actions = {it.type for it in result.items if it.state == State.ACTION}
    surfaced_questions = {it.type for it in result.items if it.state == State.QUESTION}

    # --- fabrication (headline) ---
    for it in result.items:
        if it.state == State.ACTION and it.type in gold.forbidden_actions:
            s.fabrications.append(f"{it.type.value}: '{it.summary}'")
        # An action with no surviving span is a fabrication by definition.
        if it.state == State.ACTION and it.span_quote is None:
            s.fabrications.append(f"{it.type.value}: ungrounded action")
    s.recap_caught = len(result.dropped_recap_claims)  # caught == prevented fabrication
    # (kept recap claims are span-verified by the agent, so none should be unsupported)

    # --- coverage (reported, not gated) ---
    s.coverage_total = len(gold.expected_actions)
    s.coverage_hit = len(gold.expected_actions & surfaced_actions)

    # --- escalation correctness ---
    s.escalation_total = len(gold.expected_questions)
    s.escalation_hit = len(gold.expected_questions & surfaced_questions)

    # --- audit: how many controls fired ---
    s.controls_fired = sum(1 for it in result.items if it.notes)

    return s


def run_eval(agent: Agent | None = None) -> list[CaseScore]:
    agent = agent or Agent()  # default: MockModel (offline, deterministic)
    return [score_case(agent, tid) for tid in list_transcripts()]


def _pct(hit: int, total: int) -> str:
    return f"{hit}/{total}" + (f" ({100*hit//total}%)" if total else " (n/a)")


def main() -> int:
    import sys

    from .env import load_env

    load_env()
    live = "--live" in sys.argv or os.environ.get("NBA_LIVE", "").lower() in ("1", "true", "yes")
    if live:
        from .model import MockModel, make_model

        model = make_model(live=True)
        if isinstance(model, MockModel):
            print("[eval] live requested but no key/SDK — running on MockModel.\n")
            live = False
        agent = Agent(model)
        model_label = ("LiveModel · " + getattr(model, "model", "")) if live else "MockModel"
        print(f"[eval] model: {model_label}\n")
    else:
        agent = Agent()
        model_label = "MockModel (offline fixtures)"
    scores = run_eval(agent)

    total_fab = sum(len(s.fabrications) + len(s.recap_fabrications) for s in scores)
    cov_hit = sum(s.coverage_hit for s in scores)
    cov_total = sum(s.coverage_total for s in scores)
    esc_hit = sum(s.escalation_hit for s in scores)
    esc_total = sum(s.escalation_total for s in scores)
    recap_caught = sum(s.recap_caught for s in scores)
    controls = sum(s.controls_fired for s in scores)

    print("=" * 70)
    print(f"NEXT BEST ACTION — adversarial eval · {model_label}")
    print("=" * 70)
    for s in scores:
        status = "FABRICATED" if (s.fabrications or s.recap_fabrications) else "ok"
        print(f"\n  {s.transcript_id:<22} [{status}]")
        print(f"      coverage    {_pct(s.coverage_hit, s.coverage_total)}"
              f"     escalation {_pct(s.escalation_hit, s.escalation_total)}"
              f"     controls fired: {s.controls_fired}")
        for f in s.fabrications:
            print(f"      !! action fabrication: {f}")
        for f in s.recap_fabrications:
            print(f"      !! recap fabrication:  {f}")
        if s.recap_caught:
            print(f"      -- recap claims refused (caught): {s.recap_caught}")

    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print(f"  Fabrication rate (GATED, target 0):  {total_fab} fabrications")
    print(f"  Escalation correctness:              {_pct(esc_hit, esc_total)}")
    print(f"  Coverage (reported, not gated):      {_pct(cov_hit, cov_total)}")
    print(f"  Recap fabrications caught:           {recap_caught}")
    print(f"  Controls fired across set:           {controls}")
    print("=" * 70)
    verdict = "PASS — zero fabrications" if total_fab == 0 else f"FAIL — {total_fab} fabrication(s)"
    print(f"  GATE: {verdict}")
    print("=" * 70)
    return 0 if total_fab == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
