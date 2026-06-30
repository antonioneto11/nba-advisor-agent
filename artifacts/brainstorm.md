Brainstorm — "Next Best Action" agent (post-meeting follow-up from advisor transcripts)
Context: Greenfield project built inside Advisor360. The "existing Advisor360 workflows" are first-party, not a third-party integration — which lowers integration risk for the read-write version but does not lower the compliance/suitability risk.
Problem & who has it
Who: Financial advisors in the Advisor360 platform, post client meeting, with a Parrot transcript in hand.

The pain, stated honestly: It is not that advisors can't identify follow-ups — a competent advisor leaves the meeting already knowing they need to open the 529 and chase the held-away 401k. The real pain is the time, tedium, and error cost of doing the mechanical work by hand. Three distinct costs, which do not all get solved the same way:

Time. The advisor spends ~20–40 min after every meeting typing the recap email, opening the right screens, keying in 529 details, writing the rollover note. Across a full book that's hours a week of pure overhead. Solved by drafting + pre-filling — even an action the advisor already knew about is valuable if the email is written and the workflow pre-populated, waiting for one click. This is the strongest, least-arguable part of the case, and it does not require workflow triggering to deliver.
Tedium / completeness. The boring items are exactly what leak — not the 529 (emotionally salient, remembered), but the 4th/5th follow-up, the recap email that slips three days, the held-away account mentioned in passing. The agent's value here is not forgetting — a consistent, complete sweep of every meeting.
Errors. Double-edged. Manual entry produces errors (wrong account, typo'd beneficiary, transposed amount) and an agent can reduce those. But an agent introduces a new error class: confident fabrication. "Reduces errors" is therefore conditional on grounding working — an ungrounded agent trades transcription errors for hallucination errors, and the second kind is worse because it looks correct.

This is a tedium-and-leakage problem, not a judgment problem. The agent has to be trustworthy and fast, not smart. Status quo is "annoying but survivable," so the agent must clearly beat manual, not just match it.
Why an agent (or why not)
The action types are a closed set (529, rebalance flag, rollover flag, recap email, …) and most are pattern-detectable. A classifier + templated extraction + a review screen would handle the clean cases. So the agent only earns its name on the messy middle:

follow-ups implied across several conversational turns,
half-stated client intentions,
interacting actions (roll over the 401k and that shifts the target allocation).

Verdict: Agent is justified only if the prototype is tested on genuinely ambiguous transcripts. If the demo transcripts are clean enough that a regex-and-classifier passes, this is over-engineered. The agent's job is grounded judgment under ambiguity, not extraction of the obvious.

Value stack, ordered by how defensible each claim is:

Time — drafts and pre-fills the mechanical work. Strongest; needs no triggering.
Completeness — never drops a follow-up. Strong; the anti-leakage case.
Accuracy — fewer entry errors. Real, but conditional on grounding working.

Metric caution: Do not make "reduces errors" the v1 headline metric. Optimizing error reduction tempts you to maximize auto-fill and auto-action, which pushes toward fabrication. Measure time saved per meeting and gate on fabrication rate (~zero). Accuracy is a consequence of grounding, not a target to chase directly.
The core task to de-risk first
Can the agent distinguish a follow-up the client actually implied from one it pattern-matched into existence — and when grounding is weak, surface it as a question or low-confidence flag rather than a confident queue item?

This is the escalation thesis: every surfaced action must carry the transcript span that justifies it. The failure that kills the product is a confident, plausible, fabricated action — because in a broker-dealer book the advisor's approve-click launders that fabrication into a real, Reg BI-relevant recommendation.

Two governing principles fall out of this, and both are compliance controls, not features:

(a) The error path is the compliance path. There are two error sources and they fail very differently. Transcription errors (wrong account, transposed amount) are bounded and self-announcing — they fail loudly and get caught. Fabrication errors (an action the client never requested) are invisible, because a good model makes the fabricated action plausible and well-formed. The advisor approves it; approval is a recommendation; a recommendation to rebalance or roll over carries Reg BI / suitability obligations. So a fabricated action that gets approved is not a bug — it is an unsuitable recommendation with an audit trail showing the advisor endorsed it. The error is the violation. This is why grounding is a control, not a nicety: "show me where the client asked for this" is the suitability defense. No span → not an action → it becomes a question. (Note: the recap email is also a compliance surface — a recap that misstates what was discussed is a written misrepresentation to a client. "Read-only" catches failures one step earlier; it does not make them compliance-free.)

(b) Flag suitability tension — never render a suitability verdict. Two different checks, do not conflate:

Faithfulness — "did the client actually ask for this?" Source of truth is the transcript. Defensible, because the agent only reports what was said. This is the baseline bar.

Suitability — "is this appropriate given the client's profile?" A regulated judgment (Reg BI), the advisor's legal responsibility. The agent must never assert "this action is suitable" — that puts an unaccountable system inside a regulated determination.

The safe and more valuable posture: the agent surfaces the action plus a flag when it appears inconsistent with the recorded profile ("client requested aggressive; profile on file is conservative / near-retirement — confirm before proceeding"). It raises the question to the accountable human; it does not answer it. This upgrades the value prop from "saves data-entry time" to "saves time and catches the suitability mismatch a rushed advisor would miss — without making the call itself," which is more compliant, not less.

Dependencies this introduces: (1) the agent needs read access to the client suitability profile, not just the transcript — a real PII surface to scope from system-design, not bolt on; (2) "suitability tension" needs a conservative, rule-based, explainable trigger set (risk-profile mismatch, concentration, time-horizon conflict, liquidity) that cites which rule tripped — not a vibe the model emits.

Prototype target: feed ~5–8 adversarial transcripts (implied-but-not-stated, contradictory, multi-turn, "client thinking out loud") and measure whether the agent grounds, escalates, or fabricates.
Biggest risks / open questions
Fabrication laundered by approval (the dominant risk). Advisor under time pressure approves an invented rebalance/rollover → unsuitable recommendation with the advisor's endorsement in the audit trail. The error path is the compliance path. Failure cost is wildly asymmetric (see below).
Suitability verdict vs. tension. The agent must flag profile-inconsistent actions for human review but must never assert an action is suitable — that puts an unaccountable system inside a Reg BI determination. Needs a compliance read before any read-write version, and the suitability-tension trigger set must be rule-based and explainable.
Audit chain (not just outcome). Must capture transcript span → agent confidence → what the advisor saw → approve/edit/reject → timestamp → downstream result. If compliance can't reconstruct why an action was surfaced and what the human decided, it can't be defended. Required even in the read-only version.
Client-profile data access. Suitability-tension flagging requires read access to the recorded suitability profile — a real data dependency and PII surface, in or out of v1 scope (open question, below).
Action→workflow mapping. Every action type must map to a real Advisor360 workflow. Orphan actions are dead ends; first-party here, but still a hard dependency.
Idempotency (read-write versions only). Don't double-open a 529 on a double-approve.
Entity resolution. "the new grandchild," "her 401k at Fidelity" must resolve to real records or be explicitly marked unresolved — never silently guessed.
Transcript quality / diarization. Garbage-in is the biggest upstream quality lever; who-said-what matters for grounding ("the client said less risk," not the advisor).
Consent & data handling. Meeting transcripts = client PII + financial data; recording consent and retention posture.
Failure cost (and which direction dominates)
Missed action (false negative): advisor catches it, mild annoyance, status quo. Cheap.
Fabricated action (false positive): approved invented recommendation → compliance and trust damage. Expensive.

The fabricated-action failure dominates so heavily that the whole system should be tuned "rather miss than invent." Make precision + grounding the bar for v1; improve recall later, once the extraction is trusted. This is the inverse of a consumer "helpful suggestions" feature, and getting the asymmetry right is the design.
Alternative framings considered
A. Recap-and-suggest (read-only) — RECOMMENDED FIRST. Agent drafts the recap email and surfaces evidence-linked suggestions; triggers no Advisor360 workflow. Strips out downstream integration risk and the approve-click-launders-fabrication risk in one move, while still delivering the tedium relief that is the actual value. Validates the hard part (grounded extraction + escalation) cheaply.
B. The approve-or-edit action queue that triggers live workflows (read-write). Higher value. Because the workflows are first-party at Advisor360, the integration cost is lower than for an outside builder — but the compliance cost is unchanged: an approved-but-invented rebalance is a suitability problem regardless of who owns the plumbing. The reason to defer is therefore no longer "integration is risky"; it's "don't let an approve-click launder a fabrication before the extraction is proven trustworthy." Demos best, still wrong to build first.
C. Compliance-supervision framing (flip the customer). Same transcript engine, user is supervision/compliance: "here are the follow-ups this meeting implied — were the suitability-relevant ones acted on?" Greenfield-at-Advisor360 makes this a real product line, not just a framing to hold in pocket — Advisor360 already owns the supervision relationship, and "agent flags, human decides" is the expected posture there rather than a limitation.
Recommendation: build / reshape / drop — and the smallest next step
Reshape, then build A. The idea is sound and the value (time saved on mechanical work) is real and defensible. But the version as described (B) lets an approve-click launder a possible fabrication into a real recommendation before the one thing that makes any of it safe — that the agent grounds its actions and escalates instead of inventing — has been proven.

Because the dominant value is time, and time is captured by drafting + pre-filling rather than by triggering, the read-only version delivers most of the benefit at a fraction of the risk. Triggering is the last ~10% of time saved and ~90% of the compliance risk.

Smallest next step: build the read-only recap-and-suggest prototype — drafts the recap email, surfaces evidence-linked action suggestions, triggers nothing — and point it at ~5–8 adversarial transcripts. Score on (1) fabrication rate (does it ever surface an action no transcript span supports) and (2) escalation behavior (on ambiguous input, ask/flag vs. assert). Defer all workflow triggering until that passes.

Emerging locked v1 (pending the open questions below): read-only, advisor-first. Agent drafts the recap + surfaces evidence-linked actions, each citing its transcript span; triggers nothing; flags — but does not adjudicate — suitability tension against the client profile; every action and flag auditable end to end.
Open scoping questions (greenfield decisions still needed)
These three change the shape of the PRD and aren't yet settled:

First user — advisor (action queue) vs. compliance/supervision (option C) vs. both, advisor first.
v1 triggering — live workflow triggering vs. draft+flag only vs. recap email live / rest flagged.
Goal of the build — production feature vs. concept prototype vs. portfolio/interview artifact vs. internal buy-in pitch.
Client-profile access in v1 — does the agent get read access to the suitability profile in the first build (suitability-tension flagging is in scope) or is that a fast-follow (v1 = faithfulness/grounding only)? This single answer decides whether flagging ships in v1.


The single most important thing to validate next
Grounded extraction + escalation on adversarial transcripts — does the agent attach a real transcript span to every action and downgrade-or-ask when it can't. That's a prototype, not more thinking. Everything downstream (workflow triggering, queue UX, compliance sign-off) is wasted effort until this passes.
