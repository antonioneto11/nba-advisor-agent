# Build Plan

Sequencing for the Next Best Action agent, with exit criteria per milestone. The
ordering principle: **prove the risky thing first, add value only on top of proven
safety.** Triggering is the last ~10% of value and ~90% of the risk, so it's last.

## Status at a glance

| Milestone | Scope | State |
|---|---|---|
| M1 | Extraction + escalation controls, adversarial eval, fabrication gate | ✅ done |
| M2 | Live Claude model behind the `Model` interface | ✅ done |
| M3 | Gradio worklist (act vs. confirm) + audit log | ✅ done |
| M4 | LLM-judge eval; expand adversarial set | ▶ next |
| M5 | Jump-to-evidence UX; free-text/live transcript input | planned |
| M6 | Suitability-tension flagging (needs profile access) | deferred fast-follow |
| M7 | Live workflow triggering (read-write) | deferred fast-follow |
| M8 | Compliance/supervision customer | deferred product line |

## M1 — Extraction + escalation ✅
**Built:** 5 controls (span, speaker, client-grounding, confidence, entity) + recap
verification; 6 adversarial transcripts + gold; eval gated on fabrication; 9 tests.
**Exit (met):** `GATE: PASS — 0 fabrications`, escalation 5/5, the no-ungrounded-action invariant holds.

## M2 — Live model ✅
**Built:** `LiveModel` (forced tool-use contract), defensive parsing, `make_model()`
factory with safe fallback to mock. Controls re-verify live output — safety unchanged.
**Exit (met):** live output flows through the same controls; parser coerces junk to
safe defaults; core/tests stay offline. **Validated live** on `claude-sonnet-5` over
the adversarial set: `0 fabrications · escalation 3/3 · coverage 4/4 · GATE: PASS`.
The first live run also surfaced (and we fixed) an eval-gold over-fit to the mock —
see [`data-and-evals.md`](data-and-evals.md).

## M3 — Demo surface ✅
**Built:** Gradio act-vs-confirm worklist, evidence-in-card, timestamped append-only
audit log, editable transcript + re-run, model banner.
**Exit (met):** the two-pile split and the audit chain are visible; nothing triggers a workflow.

## M4 — LLM-judge eval ▶ NEXT
**Goal:** replace gold labels with an LLM-judge for the *judgment* checks (span
sufficiency, musing-vs-request, recap faithfulness); keep deterministic checks.
**Tasks:** judge prompt + rubric; spot-check judge vs. human labels to bound error;
grow the adversarial set (more multi-turn, more contradiction shapes); wire judge
results into the report.
**Exit:** judge agreement with human spot-checks ≥ target; fabrication still gated at 0
with the judge in the loop.

## M5 — UX upgrades
Jump-to-evidence (click a span → highlight in transcript); free-text / file upload for
new transcripts (live mode). **Exit:** demo a brand-new pasted transcript end to end.

## M6 — Suitability-tension flagging (fast-follow)
**Prereq:** scoped read access to the suitability profile (PII surface; security review).
**Build:** a conservative, rule-based, explainable trigger set (risk-profile mismatch,
concentration, time-horizon conflict, liquidity) that **cites which rule tripped**.
Surface as an amber flag on the item — **never a verdict**.
**Exit:** flags fire only on rule hits, each citing its rule; no suitability assertion
anywhere; profile access logged.

## M7 — Live workflow triggering (fast-follow, read-write)
**Prereqs:** M4 passing (extraction trusted) **and** a compliance review.
**Build:** action→workflow mapping to real Advisor360 workflows; idempotency layer
(no double-open on double-approve); a pre-trigger gate; durable audit store.
**Exit:** approving an action triggers exactly once, idempotently, fully audited; a
fabricated action cannot reach a trigger (controls precede the gate).

## M8 — Compliance/supervision customer
Same transcript engine, supervision consumer: "which suitability-relevant follow-ups
did this meeting imply, were they acted on?" **Exit:** supervision view over the audit
trail; "agent flags, human decides" posture.

## Critical path & dependencies

```
M1 ─► M2 ─► M3 ─► M4 ─► M7 (triggering needs trusted extraction + compliance)
                   └─► M6 (flagging needs profile access; independent of M7)
M3 ─► M5 (UX, independent)
audit log (M1/M3) ─► M8 (supervision consumes the trace)
```

## Risks & mitigations

| Risk | Mitigation |
|---|---|
| Live model fabricates plausibly | Controls catch it structurally; M4 judge quantifies residual rate |
| Coverage chased at expense of precision | Fabrication gated, coverage only reported (data-and-evals §6) |
| Approve-click launders a fabrication | No trigger path until M7, gated behind trusted extraction + compliance |
| Profile access scope-creep | M6 scoped to specific rule fields, access-logged |

## Definition of done (v1, portfolio)
M1–M4 complete: grounded extraction + escalation, live model, demo surface, and an
LLM-judge eval — fabrication gated at 0 throughout. M5+ are enhancements; M6–M8 are
the named, deliberately-deferred fast-follows.
