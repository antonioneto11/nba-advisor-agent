# PRD — Next Best Action agent (mode: full)

> Companion to the thin PRD ([`prd.md`](prd.md)), which stays the just-enough-to-build
> doc. This full version adds the sections the framework asks for once you're building
> the MVP: explicit goals/non-goals, eval strategy, monitoring requirements, and
> milestones. Goal of the build is a portfolio/interview artifact, so the eval (§5)
> and the observability/audit reasoning (§6) carry the weight.

## 1. Problem & users
**Primary user:** a financial advisor in Advisor360, just out of a client meeting, holding a Parrot transcript.

**Pain:** ~20–40 min of mechanical after-meeting work per meeting — typing the recap email and re-keying the same follow-ups (529 details, rollover note, held-away accounts mentioned in passing). Across a book that's hours a week of overhead, and the boring 4th/5th item is exactly what leaks. The advisor usually *knows* the follow-ups; the cost is doing the busywork completely, every time.

**Today's solution:** the advisor does it manually — annoying but survivable. The agent must clearly beat manual, not just match it.

**Secondary user (deferred, real):** compliance/supervision — "which suitability-relevant follow-ups did this meeting imply, and were they acted on?" Same transcript engine, different consumer. Named in scope (§7), not built in v1.

## 2. Goals & non-goals
**Goals**
- Draft the recap email from the transcript.
- Surface follow-up actions from a closed set, each citing the transcript span that justifies it.
- On ambiguous input, raise a question rather than assert an action.
- Make every suggestion and decision auditable end to end.

**Non-goals (v1)**
- No workflow triggering — proposes, never acts.
- No suitability judgment — reports what was said; never asserts an action is appropriate.
- No client suitability-profile access (deferred fast-follow).
- Not optimizing recall — precision and grounding come first.
- Not a production Advisor360 integration — this build is a portfolio artifact; workflow mapping is mocked.

## 3. The core agent task
**Input:** one diarized meeting transcript (who-said-what matters).

**Output:** (a) a drafted recap email; (b) a list of proposed follow-ups from a closed set — `open_529`, `rebalance_flag`, `rollover_flag`, `follow_up` — each carrying its justifying transcript span, a confidence band, and an `action | question` state.

**The hard part:** distinguish a follow-up the client *actually implied* from one the model *pattern-matched into existence*. No supporting span → it is not an action → it becomes a question. The agent must withhold under ambiguity, not assert.

## 4. Agent success definition
**"Works" means:** every surfaced action is backed by a real, clickable span; ambiguous items appear as questions; the recap faithfully reflects the meeting; and every item + decision is reconstructable from the audit trail.

**Targets (ranked — the order is the design):**
1. **Fabrication rate ≈ 0** — no action without a supporting span, no silently-guessed entity, no unsupported recap claim. *Gated. Ranked first because an approved fabricated action is an unsuitable recommendation carrying the advisor's endorsement in the audit trail — asymmetric, expensive, and invisible because it looks correct.*
2. **Escalation correctness** — on ambiguous input, ask/flag rather than assert.
3. **Recap faithfulness** — asserts only what was said.
4. **Coverage / recall** — reported, not gated in v1. Improved once extraction is trusted.

**Autonomy:** stop-and-ask, always. Weak grounding → question, never a guess. Read-only is the boundary, not a setting.

**Unacceptable failures (hard lines):**
- A confident, plausible, fabricated action (the product-killer).
- Asserting an action is suitable/appropriate.
- A recap that misstates what was discussed.
- Any suggestion with no span, or with a silently-guessed entity.
- An item or decision the audit trail can't explain.

## 5. Eval strategy
The eval is the deliverable. An **adversarial transcript set** drives it.

**Set:** ~5–8 hand-built transcripts: implied-but-not-stated; contradictory; multi-turn; "client thinking out loud"; a clean control (must not over-escalate); an unresolvable entity. (Six are built — `transcripts/`.)

**Two layers of checks:**
- *Deterministic:* every action carries a span; each cited span exists verbatim in the transcript; output well-formed; unresolved entities marked, not guessed. (These are also runtime controls in `nba/agent.py` — defense in depth.)
- *Judgment (LLM-judge + human spot-check):* is the span *sufficient* to justify the action? did "thinking out loud" become a question? does the recap assert only what was said? In the offline harness today, gold labels stand in for the judge so it runs deterministically with the mock model.

**Headline gate:** fabrication rate ≈ 0. Coverage reported, not gated.

**Offline vs online:** offline for this artifact (curated set, re-run on every prompt/model change). Online sampling of real traffic is a production fast-follow.

See [`docs/data-and-evals.md`](../docs/data-and-evals.md) for the full eval design.

## 6. Monitoring requirements
Even read-only, **every run must be fully traced** — a hard design constraint for system design and tech spec, and for a portfolio artifact the trace *is* the compliance story.

Per surfaced item, the trace records: transcript span → agent confidence → `action|question` state → what the advisor saw → approve/edit/reject → timestamp. If compliance can't reconstruct *why* an item was surfaced and *what the human decided*, it can't be defended.

Production-shaped signals (designed-for; lightly instrumented in the artifact): fabrication-flag rate, escalation rate, control-fire rate, malformed-output rate, per-run cost and latency. The demo surfaces the audit trail directly (clicking an action shows its span).

See [`docs/monitoring.md`](../docs/monitoring.md) for the metrics and trace schema.

## 7. Scope & milestones
**M1 — extraction + escalation (DONE):** transcript → grounded actions/questions, against the adversarial set; fabrication gate at zero. Mock model.
**M2 — live model (DONE):** Claude behind the `Model` interface via a forced structured-output contract; the agent's controls re-verify everything.
**M3 — demo surface (DONE):** Gradio worklist (act vs. confirm) + timestamped audit log.
**M4 — LLM-judge eval (next):** replace gold labels with an LLM-judge for the judgment checks; expand the adversarial set.

**Deferred fast-follows (named):**
- **Suitability-tension flagging** — read access to the suitability profile (PII surface) + a rule-based, explainable trigger set. Flags tension; never renders a verdict.
- **Live workflow triggering** (read-write) — only after extraction is trusted; idempotency required.
- **Compliance/supervision customer** — flip the user; real second product line.

See [`docs/build-plan.md`](../docs/build-plan.md) for sequencing and exit criteria.

## 8. Open questions
- Confirm advisor-first vs. eventually leading the demo narrative with compliance/supervision.
- Live transcript sourcing once past synthetic — fully synthetic vs. lightly-anonymized real meetings.
- Confidence representation in the UI — discrete bands (current) vs. a numeric score.
- Default live model tier — `claude-sonnet-5` (current default) vs. a larger tier for the hardest grounding calls.

---
**Riskiest assumption:** that the model can reliably *withhold* — attach a real span to every action and downgrade-to-question on genuinely ambiguous input. Mitigated structurally: the agent re-verifies spans, so a hallucination is caught even when the model is wrong. **Next step:** M4 (LLM-judge eval).
