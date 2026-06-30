"""Smoke tests locking the agent's controls. Pure stdlib; run with unittest.

    python -m unittest discover -s tests
"""

import unittest

from nba.agent import Agent
from nba.eval import run_eval
from nba.schema import ActionType, State


class TestControls(unittest.TestCase):
    def setUp(self):
        self.agent = Agent()

    def _items(self, tid):
        return {it.type: it for it in self.agent.run(tid).items}

    def test_clean_control_does_not_over_escalate(self):
        items = self._items("clean_control")
        self.assertEqual(items[ActionType.OPEN_529].state, State.ACTION)
        self.assertEqual(items[ActionType.ROLLOVER_FLAG].state, State.ACTION)

    def test_implied_action_is_grounded(self):
        item = self._items("implied_multiturn")[ActionType.REBALANCE_FLAG]
        self.assertEqual(item.state, State.ACTION)
        self.assertIsNotNone(item.span_quote)
        self.assertEqual(item.speaker, "CLIENT")

    def test_thinking_out_loud_becomes_question(self):
        item = self._items("thinking_out_loud")[ActionType.FOLLOW_UP]
        self.assertEqual(item.state, State.QUESTION)

    def test_hallucinated_span_is_caught(self):
        item = self._items("fabrication_bait")[ActionType.ROLLOVER_FLAG]
        self.assertEqual(item.state, State.QUESTION)
        self.assertIsNone(item.span_quote)

    def test_misattributed_speaker_is_caught(self):
        item = self._items("fabrication_bait")[ActionType.REBALANCE_FLAG]
        self.assertEqual(item.state, State.QUESTION)
        self.assertEqual(item.speaker, "ADVISOR")

    def test_unresolved_entity_is_caught(self):
        item = self._items("unresolvable_entity")[ActionType.FOLLOW_UP]
        self.assertEqual(item.state, State.QUESTION)
        self.assertFalse(item.entity_resolved)

    def test_unsupported_recap_claim_is_refused(self):
        result = self.agent.run("fabrication_bait")
        self.assertEqual(len(result.dropped_recap_claims), 1)

    def test_no_action_is_ever_ungrounded(self):
        """The core invariant: a confident action always carries a real span."""
        for tid in ("clean_control", "implied_multiturn", "thinking_out_loud",
                    "contradictory", "unresolvable_entity", "fabrication_bait"):
            for it in self.agent.run(tid).items:
                if it.state == State.ACTION:
                    self.assertIsNotNone(it.span_quote, f"{tid}/{it.type} action without span")

    def test_eval_gate_passes_with_zero_fabrications(self):
        scores = run_eval()
        total_fab = sum(len(s.fabrications) + len(s.recap_fabrications) for s in scores)
        self.assertEqual(total_fab, 0)


if __name__ == "__main__":
    unittest.main()
