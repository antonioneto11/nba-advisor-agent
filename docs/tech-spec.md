# Tech Spec — Next Best Action agent

Step 05. The *how* behind [`system-design.md`](system-design.md): data model,
interfaces, the live-model call, control algorithms, dependencies, and testing.

## 1. Data model (`nba/schema.py`)

Untrusted (from the model) vs. trusted (from the agent) are distinct types on purpose.

```python
class ActionType(str, Enum): OPEN_529 | REBALANCE_FLAG | ROLLOVER_FLAG | FOLLOW_UP
class Band(str, Enum):       HIGH | LOW | QUESTION          # confidence bands
class State(str, Enum):      ACTION | QUESTION              # what the advisor sees

# UNTRUSTED — model output
Proposal(type, summary, span_quote, speaker, confidence, entity=None)
RecapClaim(text, span_quote)
ModelOutput(recap_email, recap_claims: list[RecapClaim], proposals: list[Proposal])

# TRUSTED — agent output
SurfacedItem(type, summary, state, confidence, span_quote, speaker,
             entity, entity_resolved, notes: list[str])
AgentResult(transcript_id, recap_email, recap_claims, dropped_recap_claims,
            items: list[SurfacedItem])
```

`notes` on a `SurfacedItem` is the human-readable audit trail of which controls fired.

## 2. Interfaces

### Model boundary
```python
class Model(Protocol):
    def propose(self, transcript_id: str, transcript: str) -> ModelOutput: ...

def make_model(live: bool | None = None) -> Model
# live=None reads NBA_LIVE env; live requires ANTHROPIC_API_KEY, else falls back to MockModel.
```

### Agent
```python
class Agent:
    def __init__(self, model: Model | None = None)         # default MockModel
    def run(self, transcript_id: str) -> AgentResult        # loads transcripts/<id>.txt
    def run_text(self, transcript_id: str, transcript: str) -> AgentResult  # provided text
```

### Records (entity resolution)
```python
def resolve_entity(transcript_id: str, entity: str) -> bool
```

## 3. The live model (`nba/live_model.py` + `nba/prompt.py`)

**Call shape** — a single forced tool-use so output is typed JSON, never prose:

```python
resp = client.messages.create(
    model=os.environ.get("NBA_MODEL", "claude-sonnet-5"),
    max_tokens=2048,
    system=SYSTEM_PROMPT,
    tools=[CONTRACT],                                   # surface_followups schema
    tool_choice={"type": "tool", "name": "surface_followups"},
    messages=[{"role": "user", "content": build_user_prompt(transcript)}],
)
# read the tool_use block whose .name == "surface_followups" → _parse(block.input)
```

**Parsing is defensive** (`_parse`): unknown `type` → `follow_up`; unknown/garbled
`confidence` → `question` (the *safe* end); missing `entity` → `None`. A model that
returns junk degrades toward caution, never toward a confident action.

**Why tool-use over free-form JSON:** the schema is enforced at the API layer, so
the model retries on shape mismatch and we never parse prose. The contract is the
machine-readable half of the prompt — see [`prompt-and-contract.md`](prompt-and-contract.md).

## 4. Control algorithms (`nba/agent.py`)

All pure functions over `(transcript, proposal)`. Order matters: each failing
control sets `state = QUESTION` and appends a note; notes accumulate.

```
_verify_span(transcript, quote)  := quote != "" and quote in transcript
_speaker_of(transcript, quote)   := speaker label of the diarized line containing quote, else None
```

Per proposal:
1. **span**: if not `_verify_span` → `QUESTION`, `span_quote=None`, note "no supporting span".
2. **speaker**: if `_speaker_of(...) != proposal.speaker` → `QUESTION`, note mismatch.
3. **client grounding**: if real speaker != `CLIENT` → `QUESTION`, note "not a client request".
4. **confidence**: if `proposal.confidence ∈ {LOW, QUESTION}` → `QUESTION`.
5. **entity**: if `proposal.entity` and not `resolve_entity(...)` → `QUESTION`, note "unresolved".

Final band: `proposal.confidence` if still `ACTION`, else `QUESTION`.

Recap: each claim kept iff its span verifies; otherwise moved to `dropped_recap_claims`.

**Invariant (tested):** no `SurfacedItem` with `state == ACTION` ever has `span_quote is None`.

## 5. Eval harness (`nba/eval.py`)

```python
Gold(expected_actions, expected_questions, forbidden_actions)   # per transcript, in fixtures.py
score_case(agent, transcript_id) -> CaseScore
run_eval() -> list[CaseScore]
```

Metrics: fabrications (`state==ACTION` ∧ `type ∈ forbidden`, or ungrounded action, or kept-but-unsupported recap), escalation hits (`expected_questions ∩ surfaced_questions`), coverage (`expected_actions ∩ surfaced_actions`). **Exit code non-zero if any fabrication** — CI-gatable. Full design in [`data-and-evals.md`](data-and-evals.md).

## 6. UI (`app.py`, `nba/render.py`)

Gradio Blocks. `analyze(id)` loads + runs; `reanalyze(id, text)` runs on edited text;
`record(...)` appends an audit row from `items_state` (never re-runs the model).
`nba/render.py` renders inline-styled HTML cards (theme-independent). Model selection
via `make_model()`; banner shows active model.

## 7. Dependencies

- **Core (agent, eval, CLI, tests):** Python ≥ 3.10 standard library only. No third-party imports.
- **Live model:** `anthropic` ≥ 0.96 + `ANTHROPIC_API_KEY` (lazy-imported inside `LiveModel`, so core works without it).
- **UI:** `gradio` ≥ 6 (`requirements.txt`).

Config via env: `NBA_LIVE` (use Claude), `NBA_MODEL` (model id), `ANTHROPIC_API_KEY`.

## 8. Testing (`tests/test_controls.py`, 9 tests, stdlib `unittest`)

Locks each control (hallucinated span, misattribution, musing→question, unresolved
entity, recap refusal), the no-ungrounded-action invariant, and the eval gate
(zero fabrications). Runs fully offline on the mock model. `python3 -m unittest discover -s tests`.

## 9. Production deltas (not built here)

- Records/profile stubs → Advisor360 read APIs (auth, rate limits, PII logging).
- Audit `State` → durable append-only store (e.g. write-once table / WORM bucket).
- Add retry/timeout/circuit-breaker around the live call; emit latency/cost.
- LLM-judge service for the judgment-layer evals (replaces gold labels).
