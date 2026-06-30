# System Design — Next Best Action agent

Step 04 of the framework. The *shape* of the system: control flow, the model
boundary, where trust lives, and how every run is made observable. The how-to-build
detail is in [`tech-spec.md`](tech-spec.md).

## 1. The one idea

**The model proposes; a deterministic control layer decides.** Everything else
follows from this. The model is powerful but untrusted; the controls are simple,
explainable, and never bypassed. Fabrication is *caught structurally*, not
prevented by trusting the prompt. This is what lets us swap a mock model for a
live one without changing the safety story.

```
                        ┌──────────────────────────────────────────┐
  transcript ─────────► │  MODEL (untrusted)                        │
  (diarized text)       │  MockModel | LiveModel(Claude)            │
                        │  forced structured-output contract        │
                        └───────────────────┬──────────────────────┘
                                            │ ModelOutput
                                            │ (recap, recap_claims, proposals)
                                            ▼
                        ┌──────────────────────────────────────────┐
                        │  AGENT — control layer (trusted, pure)    │
                        │   1 span verification                     │
                        │   2 speaker attribution                   │
                        │   3 client grounding                      │
                        │   4 confidence gating                     │
                        │   5 entity resolution ──► records lookup  │
                        │   recap-claim verification                │
                        └───────────────────┬──────────────────────┘
                                            │ AgentResult
                          ┌─────────────────┼─────────────────┐
                          ▼                 ▼                 ▼
                    Next Best Actions   Questions        Recap email
                    (state=ACTION)      (state=QUESTION) (+ refused claims)
                          │                 │                 │
                          └──────── advisor approve/edit/reject ┘
                                            │
                                            ▼
                                   AUDIT LOG (append-only)
                                   span → shown → decision → ts
```

No arrow leaves the box toward an Advisor360 workflow. Read-only is architectural.

## 2. Components

| Component | File | Trust | Responsibility |
|---|---|---|---|
| Model interface | `nba/model.py` | — | `Model` protocol; `make_model()` selects mock/live |
| Mock model | `nba/fixtures.py` | untrusted | Replays hand-authored outputs; keeps eval offline |
| Live model | `nba/live_model.py` | untrusted | Claude via forced tool-use; parses to `ModelOutput` |
| Prompt + contract | `nba/prompt.py` | — | System prompt + structured-output schema |
| **Agent (controls)** | `nba/agent.py` | **trusted** | The five controls + recap verification |
| Records lookup | `nba/records.py` | trusted | Entity resolution stub (stands in for Advisor360) |
| Schema | `nba/schema.py` | — | `ModelOutput` (untrusted) vs `SurfacedItem` (trusted) |
| Eval harness | `nba/eval.py` | trusted | Offline adversarial scoring, fabrication-gated |
| UI / surface | `app.py`, `nba/render.py`, `run.py` | — | Worklist + audit log; terminal demo |

## 3. Control flow (one run)

1. **Acquire transcript** — from `transcripts/*.txt` (demo) or pasted text (live).
2. **Model proposes** — `model.propose(id, transcript)` returns `ModelOutput`: a recap, recap-claims (text + span), and proposals (type, summary, span, speaker, confidence, entity). With the live model this is a single forced tool call; the model cannot answer in prose.
3. **Controls vet each proposal** (`Agent._vet`), in order — any failure downgrades `ACTION → QUESTION` and appends an audit note:
   - **Span verification** — the cited quote must appear verbatim in the transcript. *No span → not an action.* (Catches hallucinated spans.)
   - **Speaker attribution** — the quote's real speaker must match what the model claimed. (Catches advisor lines passed off as client requests.)
   - **Client grounding** — the span must be a CLIENT utterance.
   - **Confidence gating** — model `low`/`question` confidence never auto-promotes.
   - **Entity resolution** — any referenced record must resolve via `records.py`, else it's a question. (Catches silently-guessed accounts.)
4. **Recap verification** — every recap claim's span is checked; unsupported claims are *refused* (moved to `dropped_recap_claims`), never shown as fact.
5. **Assemble `AgentResult`** — actions, questions, recap, refused claims.
6. **Advisor decides** — approve/edit/reject per item → append-only audit entry.

The control layer is **pure and synchronous** — no I/O except the records lookup, fully deterministic given a `ModelOutput`. That's what makes it unit-testable and trustworthy.

## 4. Where state lives

- **Per-run, ephemeral:** transcript, `ModelOutput`, `AgentResult` — held in memory / Gradio `State`. No persistence in the artifact.
- **Audit log:** append-only list (Gradio `State` in the demo). In production this is the durable, write-once store — the compliance record. Designed as append-only from day one.
- **Records / entity store:** read-only lookup (`records.py` stub → Advisor360 read API in production).
- **No suitability profile** in v1 (deferred). When added, it is a separate read-only PII surface, scoped and access-logged — not folded into the transcript path.

## 5. The model boundary (why it's safe to go live)

The `Model` protocol is the only seam between trusted and untrusted code. Both
implementations return the same `ModelOutput`; the agent treats both identically
and re-verifies everything. Consequences:

- **Hallucination is contained.** A live model that invents a span fails span
  verification and is downgraded — the worst case is an over-cautious question,
  never a fabricated action.
- **The prompt is a quality lever, not a safety boundary.** It reduces how often
  the model misbehaves; the controls guarantee misbehavior is caught.
- **Determinism for eval** comes from the mock; **realism** comes from the live
  model; **safety** comes from the controls and is independent of which model runs.

## 6. Observability

Designed-in, not bolted on (PRD §6). Every run is fully traceable:

- **Per-item trace:** span → confidence → `action|question` → which controls fired (the audit notes) → what the advisor saw → decision → timestamp.
- **Run-level signals:** fabrication-flag count, escalation rate, control-fire rate, malformed-output rate, model latency/cost (live).
- **The audit log is the spine** — append-only, reconstructable, the compliance defense. See [`monitoring.md`](monitoring.md).

## 7. Failure modes & how the design absorbs them

| Failure | Absorbed by |
|---|---|
| Model hallucinates a span | Span verification → question |
| Model misattributes a client/advisor line | Speaker attribution → question |
| Model over-confidently surfaces musing | Confidence gating (+ judge in eval) |
| Model references a non-existent account | Entity resolution → question |
| Model writes an unsupported recap claim | Recap verification → refused |
| Live API down / malformed output | `make_model()` falls back to mock; parser coerces to safe defaults (unknown confidence → question) |
| Model proposes outside the closed set | Type coercion → `follow_up` |

## 8. Explicitly out of scope (architectural deferrals)

- **Workflow triggering** — no write path exists by design. Adding it later introduces an idempotency layer and a pre-trigger compliance gate.
- **Suitability flagging** — needs the profile read surface + a rule engine (explainable, rule-based — not a model vibe).
- **Multi-transcript / batch** — one meeting at a time in v1.
