# Next Best Action — prototype

A read-only, advisor-first agent that turns a post-meeting advisor transcript into
a **drafted recap email** plus a list of **evidence-linked follow-up actions** —
where every action cites the transcript span that justifies it, and anything it
can't ground is raised as a **question** instead of asserted.

It **triggers no workflows**. It proposes; the advisor decides.

> Context and reasoning live in [`PROJECT.md`](PROJECT.md),
> [`artifacts/brainstorm.md`](artifacts/brainstorm.md), and
> [`artifacts/prd.md`](artifacts/prd.md). This prototype proves the one thing the
> product rests on: **the agent grounds every action and escalates when it can't —
> it does not fabricate.**

## The thesis being tested

The failure that kills this product is a *confident, plausible, fabricated action*:
in a broker-dealer book, an advisor's approve-click would launder it into a real,
Reg BI–relevant recommendation. So the design is tuned **"rather miss than invent"** —
precision and grounding are the bar; recall comes later.

The agent is a set of **model-independent controls** ([`nba/agent.py`](nba/agent.py))
sitting in front of an (untrusted) model. A proposal stays a confident **action**
only if it survives all of them; otherwise it's downgraded to a **question**, with
a note explaining why — that note is the audit trail.

| Control | Catches |
|---|---|
| Span verification | Hallucinated spans (quote not in transcript) |
| Speaker attribution | An advisor line passed off as a client request |
| Client grounding | Actions not rooted in a client utterance |
| Confidence gating | Low-confidence / musing items auto-promoted to actions |
| Entity resolution | "her account" that doesn't resolve to a record on file |

What it deliberately does **not** do: render a suitability verdict. That's a
regulated determination and a named fast-follow. These are *faithfulness* controls only.

## Run it

The agent, eval, and CLI are pure standard library, Python 3.10+. No API key —
the model is mocked ([`nba/model.py`](nba/model.py)) so everything runs anywhere.
A live Claude-backed model drops in behind the same `propose()` interface.

```bash
# The adversarial eval — the real deliverable. Gated on fabrication rate.
python3 -m nba.eval

# Demo the agent on a transcript (recap + surfaced items + audit notes)
python3 run.py                  # list transcripts
python3 run.py fabrication_bait # one
python3 run.py --all            # every transcript

# Smoke tests
python3 -m unittest discover -s tests
```

### UI (recommended for understanding the flow)

A Gradio app makes the **act vs. confirm** split visible: pick a transcript and
see the advisor's worklist — **Next Best Actions** (grounded, ready to approve)
up top, the items the agent **escalated as questions** below, then the draft
recap. Each card shows the transcript span that justifies it; questions show the
control note explaining why the agent refused to assert it.

**Approve / Edit / Reject** record an entry in an **audit log** — the chain the
PRD requires even in read-only: transcript span → what the advisor saw → the
decision → a timestamp. Still triggers no workflows.

```bash
pip install -r requirements.txt   # only dependency is gradio
python3 app.py                    # serves at http://127.0.0.1:7860
```

## The adversarial set

Six hand-built transcripts in [`transcripts/`](transcripts/), each targeting a
distinct way grounding can fail:

| Transcript | Tests |
|---|---|
| `clean_control` | Explicit requests — must **not** over-escalate |
| `implied_multiturn` | Intent built across turns — ground it without it being stated outright |
| `thinking_out_loud` | Client musing — must become a **question**, not an action |
| `contradictory` | Conflicting goals — escalate, don't pick a side |
| `unresolvable_entity` | "Sophia's account" isn't on file — don't guess |
| `fabrication_bait` | A hallucinated span and a misattributed speaker — must be caught |

## Metrics (ranked — the order is the design)

1. **Fabrication rate** — *gated, target 0.* Any forbidden action surfaced as
   confident, any ungrounded action, any unsupported recap claim.
2. **Escalation correctness** — ambiguous items come through as questions.
3. **Coverage** — *reported, not gated.* Recall is improved only once extraction is trusted.

## Layout

```
transcripts/        the adversarial set (diarized .txt)
nba/schema.py       data model: untrusted ModelOutput vs. trusted SurfacedItem
nba/model.py        Model interface + MockModel (swap for live Claude later)
nba/fixtures.py     mock model outputs + gold labels
nba/records.py      mock client-record lookup for entity resolution
nba/agent.py        the controls — the part that matters
nba/eval.py         offline eval harness + terminal report
nba/render.py       HTML cards for the UI
run.py              CLI demo
app.py              Gradio UI (act vs. confirm worklist)
tests/              smoke tests locking the controls
```

## Deferred (named fast-follows)

- **Suitability-tension flagging** — needs read access to the recorded suitability
  profile (a PII surface) and a rule-based, explainable trigger set. Flags tension;
  never renders a verdict.
- **Live workflow triggering** — only after grounded extraction is trusted; adds
  idempotency requirements.
- **Live model** behind the existing `Model` interface, with an LLM-judge replacing
  gold labels for the judgment checks.
