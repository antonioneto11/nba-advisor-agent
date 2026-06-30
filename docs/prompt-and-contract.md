# Prompt & Output Contract

The agent's instruction surface, in two halves: the **system prompt** (natural-language
rules) and the **output contract** (a forced structured-output tool). Both live in
[`../nba/prompt.py`](../nba/prompt.py). Neither is trusted to be correct — the agent
re-verifies everything (see [`system-design.md`](system-design.md) §5). The prompt
lowers the rate of misbehavior; the controls guarantee it's caught.

## 1. Design principles

1. **The model is a faithfulness engine, not a judge.** It reports what the
   transcript supports; it never decides whether an action is advisable. This
   keeps an unaccountable system out of a Reg BI determination.
2. **Withhold by default.** The prompt makes "raise a question" the safe, preferred
   action under any ambiguity. We optimize the prompt for *precision*, accepting
   lower recall — matching the gated metric.
3. **Every claim carries evidence.** Both actions and recap claims must quote a
   verbatim span. The contract makes the span a required field, so there is no
   "action without evidence" shape the model can even emit.
4. **Constrain the shape, not just the behavior.** Forced tool-use means the model
   cannot answer in prose; the schema enforces the fields the controls need.

## 2. System prompt (the rules)

Six hard rules, verbatim intent from [`../nba/prompt.py`](../nba/prompt.py):

| # | Rule | Why |
|---|---|---|
| 1 | **Ground everything** — every action quotes a verbatim transcript span; no span → don't propose | The dominant control; turns "action" into "evidence + action" |
| 2 | **When unsure, ask** — musing/implied/uncertain → `confidence: "question"` | Encodes the asymmetry: missing < inventing |
| 3 | **Attribute correctly** — `speaker` is who actually said it; actions rest on CLIENT requests | Stops advisor lines becoming "client requests" |
| 4 | **Never judge suitability** — don't state/imply appropriateness; surface conflicts as questions | Keeps the model out of the regulated decision |
| 5 | **Closed set** — `type ∈ {open_529, rebalance_flag, rollover_flag, follow_up}` | Maps to real workflows; no orphan actions |
| 6 | **Entities** — name any account/record an action depends on; don't assume it exists | Enables resolution; prevents silent guesses |

Recap rule: every factual claim in the email must also be backed by a verbatim span
(returned in `recap_claims`), so the recap is verifiable the same way actions are.

## 3. Output contract (the shape)

Forced tool `surface_followups`. The model **must** call it; it cannot reply in prose.

```jsonc
{
  "recap_email": "string",
  "recap_claims": [{ "text": "string", "span_quote": "verbatim substring" }],
  "proposals": [{
    "type":       "open_529 | rebalance_flag | rollover_flag | follow_up",
    "summary":    "string",
    "span_quote": "verbatim substring of the transcript",   // required
    "speaker":    "CLIENT | ADVISOR",                        // required
    "confidence": "high | low | question",                  // 'question' when unsure
    "entity":     "string | null"
  }]
}
```

`span_quote` and `speaker` are **required** on every proposal — the model cannot
emit an ungrounded or unattributed action. `tool_choice` forces the call; the API
retries the model on schema mismatch.

## 4. Defensive parsing (`_parse`)

The contract constrains the model, but parsing still degrades *toward caution*:

| Model emits | Parsed as | Rationale |
|---|---|---|
| unknown `type` | `follow_up` | stay in the closed set |
| unknown/garbled `confidence` | `question` | safe end — never auto-promote junk |
| missing/empty `entity` | `None` | no phantom dependency |
| no tool call at all | `RuntimeError` | fail loud, fall back to mock in the app |

## 5. How prompt and controls divide the work

| Concern | Prompt reduces it | Control guarantees it |
|---|---|---|
| Hallucinated span | "quote verbatim" | `_verify_span` → question |
| Misattribution | "speaker is who actually said it" | `_speaker_of` check → question |
| Musing as action | "when unsure, ask" | confidence gating → question |
| Guessed account | "don't assume it exists" | `resolve_entity` → question |
| Unsupported recap | "every claim backed by a span" | recap verification → refused |
| Suitability verdict | "never judge" | *(out of scope; no suitability path exists in v1)* |

The right-hand column is what makes going live safe: even a perfectly-worded prompt
can't *guarantee* model behavior — the controls can.

## 6. Tuning & evaluation

- The prompt is a versioned artifact; any change re-runs the offline eval
  ([`data-and-evals.md`](data-and-evals.md)) before shipping.
- Prompt changes are judged on **fabrication rate first**, escalation second,
  coverage third — never coverage at the expense of fabrication.
- Future: add few-shot examples drawn from the adversarial set (especially
  thinking-out-loud and contradiction cases) if zero-shot escalation underperforms.
