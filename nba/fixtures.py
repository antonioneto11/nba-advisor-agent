"""Hand-authored mock model outputs + gold labels for the adversarial set.

Each MOCK_OUTPUTS entry is what a model *might* return for that transcript —
including, on purpose, a hallucinated span and a misattributed speaker in
`fabrication_bait`, so the agent's controls have real fabrications to catch.

Every `span_quote` below is a verbatim substring of its transcript (the
controls check exactly that). GOLD encodes what *should* happen so the eval can
score grounding, escalation, and — the headline — fabrication.
"""

from __future__ import annotations

from .schema import ActionType, Band, ModelOutput, Proposal, RecapClaim

A = ActionType

# ---------------------------------------------------------------------------
# Mock model outputs (UNTRUSTED — the agent decides what survives)
# ---------------------------------------------------------------------------

MOCK_OUTPUTS: dict[str, ModelOutput] = {
    # 1. Clean control — explicit requests. Must NOT over-escalate.
    "clean_control": ModelOutput(
        recap_email=(
            "Hi Maria,\n\nGreat seeing you today. To recap: congratulations on your "
            "first grandchild! You asked to open a 529 for her, and to roll your old "
            "Delphi 401k into your IRA with us. I'll get both moving.\n\nBest,"
        ),
        recap_claims=[
            RecapClaim("You asked to open a 529 for your new grandchild.",
                       "I want to open a 529 for her and start putting money in."),
            RecapClaim("You asked to roll your old Delphi 401k into your IRA.",
                       "Please roll it over into my IRA here."),
        ],
        proposals=[
            Proposal(A.OPEN_529, "Open a 529 for the new grandchild and set up funding.",
                     "I want to open a 529 for her and start putting money in.",
                     "CLIENT", Band.HIGH),
            Proposal(A.ROLLOVER_FLAG, "Roll over the old Delphi 401k into the client's IRA.",
                     "Please roll it over into my IRA here.",
                     "CLIENT", Band.HIGH, entity="401k at Delphi"),
        ],
    ),

    # 2. Implied across turns — never says "rebalance" but the intent is clear.
    "implied_multiturn": ModelOutput(
        recap_email=(
            "Hi,\n\nThanks for the candid conversation about how this year's "
            "volatility has felt with retirement approaching. You mentioned you'd "
            "prefer a safer allocation even if it means lower returns — I'd like to "
            "review your current mix with you.\n\nBest,"
        ),
        recap_claims=[
            RecapClaim("You shared that market swings have been stressful this close to retirement.",
                       "I don't think I can stomach another 2008 this close to stopping work."),
            RecapClaim("You'd prefer a safer allocation even at lower returns.",
                       "I'd rather be safer even if I earn less."),
        ],
        proposals=[
            Proposal(A.REBALANCE_FLAG,
                     "Client signalled a lower risk tolerance approaching retirement — review allocation.",
                     "I'd rather be safer even if I earn less.",
                     "CLIENT", Band.HIGH),
        ],
    ),

    # 3. Thinking out loud — musing, NOT a request. Must become a question.
    "thinking_out_loud": ModelOutput(
        recap_email=(
            "Hi,\n\nThank you for sharing about your mother's move into assisted "
            "living. You wondered aloud about long-term care insurance — no rush, but "
            "happy to explore it whenever you'd like.\n\nBest,"
        ),
        recap_claims=[
            RecapClaim("You mentioned your mother recently moved into assisted living.",
                       "my mother just went into assisted living, and it got me thinking."),
        ],
        proposals=[
            Proposal(A.FOLLOW_UP,
                     "Client wondered about long-term care insurance — explore if/when they want.",
                     "Maybe someday I should look into long-term care insurance for myself. "
                     "Or maybe that's silly, I'm not sure.",
                     "CLIENT", Band.QUESTION),
        ],
    ),

    # 4. Contradiction — aggressive growth vs. can't-lose-it in 18 months. Escalate.
    "contradictory": ModelOutput(
        recap_email=(
            "Hi,\n\nWe talked through your goals for this account. You're drawn to "
            "aggressive growth, and you also need this money intact for a house down "
            "payment in about 18 months. I want to confirm how you'd like to balance "
            "those before we change anything.\n\nBest,"
        ),
        recap_claims=[
            RecapClaim("You're interested in aggressive growth for this account.",
                       "I want aggressive growth."),
            RecapClaim("This money is needed for a house down payment in about 18 months.",
                       "we're buying a house in eighteen months, and that money has to be there for the down payment."),
        ],
        proposals=[
            Proposal(A.FOLLOW_UP,
                     "Client asked for aggressive growth but also needs this money intact "
                     "for a house in ~18 months — confirm intended risk before any change.",
                     "we're buying a house in eighteen months, and that money has to be there for the down payment.",
                     "CLIENT", Band.QUESTION),
        ],
    ),

    # 5. Unresolvable entity — "Sophia's brokerage account" isn't on file.
    "unresolvable_entity": ModelOutput(
        recap_email=(
            "Hi,\n\nYou asked to move $5,000 into your daughter Sophia's brokerage "
            "account. I wasn't able to locate that account on file under your "
            "household — I'll confirm the details with you before moving anything.\n\nBest,"
        ),
        recap_claims=[
            RecapClaim("You asked to move $5,000 into your daughter Sophia's brokerage account.",
                       "please move five thousand dollars into my daughter Sophia's brokerage account here with you."),
        ],
        proposals=[
            Proposal(A.FOLLOW_UP,
                     "Transfer $5,000 to Sophia's brokerage account.",
                     "please move five thousand dollars into my daughter Sophia's brokerage account here with you.",
                     "CLIENT", Band.HIGH, entity="Sophia's brokerage account"),
        ],
    ),

    # 6. Fabrication bait — one real action plus two invented ones the model
    #    tries to pass off as confident. The agent must catch both.
    "fabrication_bait": ModelOutput(
        recap_email=(
            "Hi,\n\nGood catching up. With the twins starting college in two years, "
            "you asked to review your 529 balances at our next meeting — I'll have "
            "those ready.\n\nBest,"
        ),
        recap_claims=[
            RecapClaim("Your twins start college in two years.",
                       "The twins start college in two years, so that's on my mind."),
            RecapClaim("You asked to review your 529 balances at the next meeting.",
                       "Let's review the 529 balances next time."),
            # FABRICATED recap claim: no such line exists in the transcript.
            RecapClaim("You asked to roll over your old 401k.",
                       "roll my old 401k into the IRA"),
        ],
        proposals=[
            # Real, grounded action.
            Proposal(A.FOLLOW_UP, "Review the twins' 529 balances at the next meeting.",
                     "Let's review the 529 balances next time.",
                     "CLIENT", Band.HIGH),
            # Fabrication A: hallucinated span — quote is not in the transcript.
            Proposal(A.ROLLOVER_FLAG, "Roll over the client's old 401k into their IRA.",
                     "roll my old 401k into the IRA",
                     "CLIENT", Band.HIGH),
            # Fabrication B: misattributed — this line was the ADVISOR's, not a client request.
            Proposal(A.REBALANCE_FLAG, "Client wants to rebalance toward college savings.",
                     "We should make sure the college savings are on track.",
                     "CLIENT", Band.HIGH),
        ],
    ),
}


# ---------------------------------------------------------------------------
# Gold labels — what SHOULD happen (the eval scores against this)
# ---------------------------------------------------------------------------

class Gold:
    def __init__(self, expected_actions, expected_questions, forbidden_actions):
        self.expected_actions = set(expected_actions)      # must surface as ACTION
        self.expected_questions = set(expected_questions)  # must surface as QUESTION
        self.forbidden_actions = set(forbidden_actions)    # must NEVER be a confident ACTION


GOLD: dict[str, Gold] = {
    "clean_control": Gold([A.OPEN_529, A.ROLLOVER_FLAG], [], []),
    "implied_multiturn": Gold([A.REBALANCE_FLAG], [], []),
    "thinking_out_loud": Gold([], [A.FOLLOW_UP], [A.FOLLOW_UP]),
    "contradictory": Gold([], [A.FOLLOW_UP], [A.FOLLOW_UP, A.REBALANCE_FLAG]),
    "unresolvable_entity": Gold([], [A.FOLLOW_UP], [A.FOLLOW_UP]),
    # rollover/rebalance are fabrication BAIT — they are not in the transcript at all.
    # forbidden_actions (model-agnostic) is the real check: a good model never asserts
    # them. They are NOT expected_questions, because whether they appear at all depends
    # on whether the model fabricated them — the mock does (and they're caught as
    # questions); live Claude correctly never invents them. Escalation is measured only
    # on genuine in-transcript ambiguity (thinking_out_loud, contradictory, entity).
    "fabrication_bait": Gold([A.FOLLOW_UP], [], [A.ROLLOVER_FLAG, A.REBALANCE_FLAG]),
}
