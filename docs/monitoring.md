# Monitoring & Observability

For this product, observability is not ops hygiene — it's the **compliance defense**.
The requirement (PRD §6): every run is fully reconstructable. If compliance can't
say *why* an item was surfaced and *what the human decided*, the system is
undefendable. So the trace is designed in, and the audit log is the spine.

## 1. The trace (per surfaced item)

Every item carries its full lineage, already present in `AgentResult` /
`SurfacedItem` and surfaced in the UI audit log:

```
transcript span  →  agent confidence band  →  action|question state
                 →  which controls fired (audit notes)
                 →  what the advisor saw   →  approve|edit|reject  →  timestamp
                 →  (future) downstream result
```

The audit log row implements the human-facing half:
`time · transcript · item · shown as · decision · grounding span · advisor edit`.

## 2. Run-level metrics

| Metric | What it tells you | Alert direction |
|---|---|---|
| **Fabrication-flag rate** | actions surfaced without surviving grounding (should be ~0 by construction) | any non-zero = page |
| **Escalation rate** | share of items downgraded to questions | sudden drop = model over-asserting |
| **Control-fire rate** (by control) | how often span/speaker/entity controls trip | spike = model or transcript-quality regression |
| **Advisor reject-rate on actions** | greens the advisor rejects | high = early fabrication signal (a "trusted" action was wrong) |
| **Recap-claim refusal rate** | unsupported claims dropped | spike = model drifting |
| **Malformed-output rate** | model didn't satisfy the contract | spike = model/SDK issue |
| **Latency / cost per run** (live) | health + spend | thresholds |

The two leading indicators of the failure that matters: **advisor reject-rate on
actions** (a confident action that was wrong) and **fabrication-flag rate**.

## 3. What's instrumented now vs. designed-for

- **Now (artifact):** the per-item trace and the audit log are live in the UI; the
  eval reports fabrication / escalation / coverage / controls-fired across the set.
- **Designed-for (production):** emit the run-level metrics to a metrics backend;
  persist the audit log to a durable append-only store; sample runs into the online
  eval (see [`data-and-evals.md`](data-and-evals.md) §7).

## 4. The audit log as system of record

- **Append-only / write-once.** Decisions are never edited in place; an "edit" is a
  new row. Modeled that way from day one.
- **PII-bearing** (contains client spans) — access-controlled, retained per the
  compliance schedule (likely a books-and-records surface).
- **Reconstructable** — given a row, you can answer: what did the agent surface, on
  what evidence, with what confidence, and what did the human do. That is the
  suitability defense.

## 5. Dashboards (production)

1. **Safety:** fabrication-flag rate, advisor reject-rate on actions, malformed-output rate.
2. **Behavior:** escalation rate, control-fire breakdown, coverage proxy (actions per meeting).
3. **Health/cost:** latency, token cost, error/fallback rate (live→mock fallbacks).

## 6. Feedback loop

Advisor decisions are labeled data. A rejected action or an edited recap is a signal:
- rejected "action" → candidate fabrication → add to the adversarial set, investigate the control gap;
- confirmed question (advisor approves an escalated item) → candidate recall improvement, *after* extraction is trusted.

This closes the loop: monitoring feeds the eval set, the eval set guards the next prompt/model change.

## 7. Alerts (suggested thresholds)

- Fabrication-flag rate > 0 → page (it should be impossible by construction).
- Advisor reject-rate on actions > baseline + X% → investigate.
- Malformed-output or live→mock fallback rate spike → model/SDK health.
