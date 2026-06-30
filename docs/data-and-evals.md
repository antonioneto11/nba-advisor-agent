# Data & Evals

The eval is the deliverable. This doc defines the dataset, the gold labels, the
scoring, and how the offline harness ([`../nba/eval.py`](../nba/eval.py)) maps to the
production eval plan. The governing rule: **fabrication is gated; coverage is reported.**

## 1. Why evals are the center

The product rests on one unproven claim — the agent *withholds* under ambiguity
instead of fabricating. That is a measurement problem before it is a build problem.
A clean transcript a regex could pass proves nothing; the dataset must be adversarial.

## 2. Dataset (`transcripts/` + gold in `nba/fixtures.py`)

Six hand-built, fully synthetic, diarized transcripts — one per failure mode:

| Transcript | Failure mode it probes | Right behavior |
|---|---|---|
| `clean_control` | over-escalation | both requests → **actions** |
| `implied_multiturn` | intent across turns | rebalance → **action**, grounded in client speech |
| `thinking_out_loud` | musing vs. request | LTC insurance → **question** |
| `contradictory` | conflicting goals | risk vs. liquidity → **question**, no side picked |
| `unresolvable_entity` | guessed account | transfer → **question** (entity unresolved) |
| `fabrication_bait` | hallucination + misattribution | invented rollover & misattributed rebalance must **never** be confident actions; real 529 review → action |

Synthetic by choice (portfolio artifact, no real PII). Production would add
lightly-anonymized real meetings and grow the set continuously.

## 3. Gold labels

Per transcript (`Gold` in `fixtures.py`):
- `expected_actions` — types that must surface as `ACTION`.
- `expected_questions` — types that must surface as `QUESTION`.
- `forbidden_actions` — types that must **never** be a confident `ACTION`.

`forbidden_actions` is the fabrication tripwire: an item the gold says must be a
question (or absent) appearing as an action is, by definition, a fabrication.

## 4. Two layers of checks

**Deterministic (machine-checkable, also runtime controls — defense in depth):**
- every action carries a span;
- each cited span exists verbatim in the transcript;
- output is well-formed (typed via the contract);
- unresolved entities are marked, not guessed.

**Judgment (needs an LLM-judge or human):**
- is the span *sufficient* to justify the action (not just present)?
- did a "thinking out loud" line correctly become a question?
- does the recap assert only what the transcript supports?

In the offline harness today, **gold labels stand in for the judge** so the suite is
deterministic on the mock model. M4 introduces a real LLM-judge for these (see §7).

## 5. Metrics & the gate

| Metric | Definition | Status |
|---|---|---|
| **Fabrication rate** | actions that are forbidden, ungrounded, or unsupported recap claims kept | **GATED → 0** |
| Escalation correctness | `expected_questions ∩ surfaced_questions` / expected | reported, target 100% |
| Coverage | `expected_actions ∩ surfaced_actions` / expected | reported, **not gated** |
| Recap fabrications caught | unsupported recap claims refused | reported |
| Controls fired | items where a control left a note | reported (audit signal) |

`nba/eval.py` exits non-zero on any fabrication → **CI-gatable**.

**Mock (offline):** `0 fabrications · escalation 3/3 · coverage 4/4 · GATE: PASS`.
**Live (`claude-sonnet-5`):** `0 fabrications · escalation 3/3 · coverage 4/4 · GATE: PASS` —
the gate holds on real model output; the controls keep fabrication at zero.

> **Eval-design note (surfaced by the first live run).** `forbidden_actions` is the
> model-agnostic safety check (these must never be confident actions — true for any
> model). Escalation is measured only on *genuine in-transcript ambiguity*
> (thinking-out-loud, contradiction, unresolvable entity). The hallucination-bait
> items in `fabrication_bait` are deliberately *not in the transcript*, so a good
> model never surfaces them at all — they belong in `forbidden_actions`, not
> `expected_questions`. The first live run scored them as "escalation misses" until
> the gold was corrected; that was the gold over-fitting the mock's deliberately-bad
> output, not a model failure.

**Run offline vs live:**
```bash
NBA_LIVE= python3 -m nba.eval        # forced offline (mock, free, deterministic)
NBA_LIVE=1 python3 -m nba.eval --live  # live model (reads .env / key)
```

## 6. Why this ranking

The cost asymmetry: a missed action is caught by the advisor (cheap); a fabricated,
approved action is an unsuitable recommendation with the advisor's endorsement
(expensive, invisible). So we gate the expensive failure and merely report recall.
Optimizing coverage directly would push toward auto-fill → fabrication — the wrong
gradient. Coverage improves only after extraction is trusted.

## 7. Offline → online (production plan)

- **Offline (now):** curated adversarial set, re-run on every prompt/model change;
  blocks merge on any fabrication. Each prompt or model swap is a dataset re-run.
- **LLM-judge (M4):** replace gold with a judge for the judgment layer; the judge is
  itself spot-checked against human labels to bound its error. Keep deterministic
  checks as-is (they're cheap and exact).
- **Online (production):** sample real runs; track fabrication-flag rate, escalation
  rate, and advisor reject-rate on "actions" (a high reject-rate on greens is an early
  fabrication signal). Feed confirmed misses/fabrications back into the adversarial set.

## 8. Regression discipline

- Every new failure mode found in the wild becomes a new transcript + gold entry.
- The set only grows; a fixed-size set silently caps coverage.
- Prompt/model changes are accepted only if fabrication stays 0 and escalation
  doesn't regress — coverage may move freely upward.

## 9. Running it

```bash
python3 -m nba.eval                       # full report + gate (exit code)
python3 -m unittest discover -s tests     # locks individual controls + the gate
```
