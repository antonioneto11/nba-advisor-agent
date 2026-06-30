# UX Spec

The UX has one job: make the **act-vs-confirm** distinction obvious, and make every
suggestion's **evidence one glance away**. The interface is the trust surface — if
the advisor can't instantly see why an item was surfaced, the grounding work is wasted.
Implemented in [`../app.py`](../app.py) + [`../nba/render.py`](../nba/render.py).

## 1. Design principles

1. **Two piles, never one.** Grounded actions and escalated questions are visually
   separated. A blended "suggestions" list would let a question masquerade as an action.
2. **Evidence in the card, not a click away.** Each item shows its transcript span
   inline. The advisor verifies without leaving the card.
3. **The safe direction is visible.** When the agent withholds, it says *why* (the
   control note). Over-escalation reads as caution, not as a bug.
4. **Nothing fires.** No control in the UI triggers a workflow. Approve/Edit/Reject
   record a decision; they don't act.
5. **Calm, not clever.** This is a tedium tool. It should feel fast and trustworthy,
   not smart. Muted palette, one accent per state.

## 2. Layout

```
┌───────────────────────────── Next Best Action ──────────────────────────────┐
│  (header: what it does · read-only · active model)                           │
├──────────────────────────────┬───────────────────────────────────────────────┤
│ LEFT (scale 4)               │ RIGHT (scale 6) — the worklist                │
│                              │  [ N ready · N confirm · N caught ]  summary  │
│ Transcript ▼ (picker)        │                                               │
│ "what this case tests"       │  ✅ Next Best Actions                          │
│                              │     ┌ green card ─────────────────┐           │
│ Transcript (editable)        │     │ TYPE · confidence            │           │
│ [ Re-run on this transcript ]│     │ summary                      │           │
│                              │     │ span (CLIENT): "…"           │           │
│                              │     └──────────────────────────────┘           │
│                              │                                               │
│                              │  ⚠️ Needs your confirmation                    │
│                              │     ┌ amber card ─────────────────┐           │
│                              │     │ TYPE · confirm               │           │
│                              │     │ summary                      │           │
│                              │     │ span / "no span" + reason    │           │
│                              │     └──────────────────────────────┘           │
│                              │                                               │
│                              │  ✉️ Recap email (draft) ▸ (accordion)          │
├──────────────────────────────┴───────────────────────────────────────────────┤
│ 🧾 Record a decision  ·  audit chain (read-only)                              │
│   pick item ▾   [edit text]   [Approve] [Edit] [Reject]   │  Audit log table  │
└───────────────────────────────────────────────────────────────────────────────┘
```

## 3. Color & state semantics

| State | Accent | Means |
|---|---|---|
| Action | green | grounded, ready to approve, pre-filled, one click from done |
| Question | amber | agent could not assert — weak/missing grounding; advisor decides |
| Unresolved entity | amber, bold | record not on file — explicitly *do not guess* |
| Refused recap claim | amber callout | claim the agent dropped for lack of support |

Green appears **only** when every control passed. The advisor learns to trust green.

## 4. The action card

- Type badge + confidence band (top row).
- One-line summary (what the follow-up is).
- **Evidence block:** the verbatim span, labeled with the real speaker.
- Entity line if applicable (resolved / UNRESOLVED).
- No per-card buttons — decisions are recorded in the audit panel (one consistent control).

## 5. The question card

Everything the action card has, plus:
- **Why it's a question** — the accumulated control notes ("No supporting span…",
  "attributed to CLIENT but spoken by ADVISOR", "could not resolve '…'").
- Either the span (if it existed but failed another check) or an explicit
  "no transcript span supports this" block.

## 6. Key interactions

| Interaction | Result |
|---|---|
| Pick a transcript | Worklist re-renders; "what this tests" note updates; audit log persists |
| Edit transcript → Re-run | Re-runs the agent (live model re-extracts) on the edited text |
| Pick item → Approve/Edit/Reject | Appends a row to the audit log: time · transcript · item · shown-as · decision · span · edit |
| Expand recap accordion | Shows the draft email + any refused claims |

## 7. Audit panel (the compliance UX)

A running table: `time · transcript · item · shown as · decision · grounding span · advisor edit`.
This is the human-facing face of the audit chain — it makes "we can reconstruct what
the advisor saw and decided" *visible*, which is the point for a portfolio/compliance story.
Read-only; append-only; never cleared by re-analysis.

## 8. Empty & edge states

- **No actions:** "No actions ready to approve." (not an error — a clean meeting)
- **No questions:** "Nothing the agent had to escalate." (the clean-control case)
- **Live model unavailable:** header shows `MockModel`; banner explains how to enable live.
- **Edited transcript with no matching mock output (offline):** mock raises clearly;
  live mode handles arbitrary text.

## 9. Accessibility & robustness

- Inline styles → renders consistently regardless of Gradio theme.
- Color is paired with a text label (badge, "confirm", "UNRESOLVED") — never color alone.
- Spans are shown as quoted text, copyable.

## 10. Deferred UX

- Click-a-span-to-highlight-in-transcript (jump-to-evidence) — strong demo upgrade.
- Free-text / file upload of a new transcript (live mode).
- Suitability-tension banner on an item (when flagging ships) — amber, cites the rule, never a verdict.
