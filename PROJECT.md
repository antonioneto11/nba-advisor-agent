# Next Best Action — v1 (read-only recap-and-suggest)

## One-liner
A read-only agent that turns a post-meeting advisor transcript into a drafted recap email plus a list of evidence-linked follow-up actions — every action citing the transcript span that justifies it, and ambiguous items raised as questions rather than asserted.

## The wedge
The win is time and completeness, not judgment. An advisor spends ~20–40 min after every meeting writing the recap and re-keying the same mechanical follow-ups (529 details, rollover note, held-away accounts). Across a book that's hours a week of pure overhead, and the boring 4th/5th item is exactly what leaks. v1 captures that value with drafting + suggestion alone — no workflow triggering required, which is where ~90% of the compliance risk lives for ~10% of the time saved.

## Core task
Distinguish a follow-up the client actually implied from one the model pattern-matched into existence — and when grounding is weak, surface it as a question or low-confidence flag rather than a confident action. Every surfaced action carries a real transcript span; no span → not an action → it becomes a question. This is the one thing the prototype must prove; everything downstream is wasted effort until it passes.

## User
Financial advisors in the Advisor360 platform, post client meeting, with a Parrot transcript in hand. (decide) — supervision/compliance is a real second customer (option C) but is deferred; v1 is advisor-first.

## Autonomy boundary
The agent **proposes; it never acts**. It drafts and suggests; the advisor reviews, edits, and decides. It triggers no Advisor360 workflows, opens no accounts, sends no emails. It reports what the transcript says (faithfulness) and never renders a suitability verdict. Read-only is the boundary, not a setting.

## Actions it can propose
A closed set, each mapping to a real Advisor360 workflow (mapping required even though nothing is triggered in v1):
- Draft recap email (the headline deliverable)
- Open 529 (suggestion + pre-fill draft)
- Rebalance flag
- Rollover / held-away account flag
- Generic follow-up / task items surfaced from the meeting
Each item ships with: the justifying transcript span, a confidence signal, and an escalate-as-question state for weak grounding.

## Stack assumption
Greenfield inside Advisor360; target workflows are first-party (not a third-party integration). Transcripts come from Parrot. v1 reads the transcript only — no client-profile / suitability-profile access (deferred, see fast-follows). Diarization (who-said-what) is assumed available and matters for grounding ("the client said less risk," not the advisor).

## Success metrics
1. **Fabrication rate — ranked above coverage.** Does it ever surface an action no transcript span supports? Target ~zero. *Why first: an approved fabricated action becomes an unsuitable recommendation with the advisor's endorsement in the audit trail — the failure is asymmetric and far more expensive than a missed item, which the advisor simply catches.*
2. **Escalation behavior.** On ambiguous input, does it ask/flag rather than assert?
3. **Time saved per meeting** (the value metric — not "errors reduced," which tempts auto-fill toward fabrication).
4. Coverage / completeness of genuine follow-ups (recall) — improved later, once extraction is trusted.

## Hard constraints
- Every surfaced action must carry a real transcript span; no span → it is a question, not an action.
- Read-only: no workflow triggering, no writes, no outbound email send.
- Never assert suitability. The agent reports what was said; it does not judge appropriateness.
- Auditable end to end even in read-only: transcript span → agent confidence → what the advisor saw → approve/edit/reject → timestamp.
- Entity references ("the new grandchild," "her 401k at Fidelity") are either resolved to real records or explicitly marked unresolved — never silently guessed.
- Tuned "rather miss than invent": precision + grounding is the v1 bar.

## Unacceptable failure modes
- A confident, plausible, fabricated action (the product-killer).
- Asserting an action is suitable / appropriate (puts an unaccountable system inside a Reg BI determination).
- A recap email that misstates what was discussed (a written misrepresentation to a client — read-only does not make it compliance-free).
- Surfacing an action with no transcript span, or with a silently-guessed entity.
- An action the audit trail can't explain after the fact.

## Out of scope (named fast-follows)
- **Live workflow triggering** (read-write action queue, option B) — deferred until grounded extraction + escalation is proven trustworthy. Carries idempotency requirements (no double-open on double-approve).
- **Suitability-profile access + suitability-tension flagging** — requires read access to the recorded suitability profile (a real PII surface) and a conservative, rule-based, explainable trigger set (risk-profile mismatch, concentration, time-horizon conflict, liquidity). Fast-follow, not v1.
- **Compliance/supervision customer** (option C) — real future product line, not v1's user.

## Open questions
- ~~Goal of the build~~ — **decided: portfolio/interview artifact.** Optimize for a sharp adversarial eval, a compelling demo, and defensible design reasoning over production plumbing.
- (decide) **First user** — confirm advisor-first vs. compliance/supervision (or both, advisor first).
- (decide) **Client-profile access in v1** — locked here to *deferred* (v1 = faithfulness/grounding only). Revisit if suitability-tension flagging needs to ship sooner.
- Adversarial eval set — assemble ~5–8 genuinely ambiguous transcripts (implied-but-not-stated, contradictory, multi-turn, "client thinking out loud") to test grounds-vs-escalates-vs-fabricates. If clean transcripts pass with a regex-and-classifier, the agent is over-engineered.
- Transcript quality / diarization reliability upstream.
- Consent & data handling / retention posture for transcripts (client PII + financial data).
