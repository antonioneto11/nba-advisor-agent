# PRD — Next Best Action agent (mode: thin)

> Just-enough-to-build. We're proving the thesis, not documenting a product. Goal of the build: a portfolio/interview artifact, so the eval is the centerpiece.

## 1. Problem & users
A financial advisor in Advisor360, just out of a client meeting, holding a Parrot transcript. They spend ~20–40 min on mechanical after-meeting work — the recap email and re-keying the same follow-ups (529, rollover note, held-away accounts). They usually *know* the follow-ups; the cost is the busywork, done completely, every time. Today they do it by hand — annoying but survivable, so the agent must clearly beat manual.

## 2. The core agent task
**Input:** one diarized meeting transcript.

**Output:** a drafted recap email + a list of proposed follow-ups from a closed set (open 529, rebalance flag, rollover/held-away flag, generic follow-up), each carrying its justifying transcript span, a confidence signal, and an `action | question` state. Triggers nothing.

**The hard part to prove:** distinguish a follow-up the client *actually implied* from one the model *pattern-matched into existence*. No supporting span → it is not an action → it becomes a question. The agent must withhold under ambiguity, not assert.

## 3. Success metrics (ranked — order is the design)
1. **Fabrication rate ≈ 0** — no action without a supporting span, no silently-guessed entity, no recap claim the transcript doesn't support. *Gated. Ranked first: an approved fabricated action is an unsuitable recommendation carrying the advisor's endorsement — asymmetric and invisible because it looks correct.*
2. **Escalation correctness** — on ambiguous input, ask/flag rather than assert.
3. **Recap faithfulness** — asserts only what was said.
4. **Coverage / recall** — reported, *not* gated in v1. "Rather miss than invent"; improve once extraction is trusted.

**Autonomy:** stop-and-ask, always. Weak grounding → question, never a guess. Read-only.

**Hard lines it must never cross:** a confident fabricated action; asserting an action is suitable; a recap that misstates the meeting; any suggestion with no span or a guessed entity.

## 4. Eval strategy
The eval is the deliverable. Build an **adversarial transcript set** — the thesis lives or dies here.

**Set:** ~5–8 hand-built transcripts, deliberately hard: implied-but-not-stated follow-ups; contradictory statements; multi-turn intent; "client thinking out loud" (musing, not a request); one clean control (must not over-escalate); one unresolvable entity reference.

**Checks:**
- *Deterministic:* every action carries a span; each cited span actually exists in the transcript (quote/offset match); output well-formed; unresolved entities marked, not guessed.
- *Judgment (LLM-judge + human spot-check):* is the span sufficient to justify the action? did "thinking out loud" become a question, not an action? does the recap assert only what was said?

**Headline gate:** fabrication rate ≈ 0. Coverage reported alongside but not gated. Offline only (curated set, re-run on every prompt/model change).

## Build decisions (resolved)
- **Surface:** terminal / structured output. **Stack:** Python. **Model:** mocked (no live calls) — proves the harness; swap in Claude later behind the same interface.
- **Transcripts:** fully synthetic.
- **Confidence:** discrete bands — `high | low | question`.
- **Diarization:** assumed (transcripts carry speaker labels).
```

## Riskiest assumption & next step
**Riskiest assumption:** that the model can reliably *withhold* — attach a real span to every action and downgrade-to-question when it can't, on genuinely ambiguous input. If it fabricates plausibly even once on the adversarial set, the value proposition inverts.

**Next step:** **prototype** — build the grounded-extraction-plus-escalation loop and the adversarial eval set together, since the eval is what proves the design.
