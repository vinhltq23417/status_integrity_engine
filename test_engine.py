import unittest

from engine import DEFAULT_THRESHOLDS, apply_event, permit


class ApplyEventWorkedExamples(unittest.TestCase):
    def test_one_hand_written_example_for_each_event_table_row(self):
        before = {"E": 2, "L": 2, "A": 2, "C": 2}
        examples = [
            {
                "row": "material content change (reason subtype)",
                "event": "content_reason_change",
                "compatibility": None,
                "after": {"E": "U", "L": 2, "A": "U", "C": "U"},
                "impact": ["E", "A", "C"],
            },
            {
                "row": "use escalation",
                "event": "use_escalation",
                "compatibility": {"E": True, "L": False, "C": True},
                "after": {"E": 2, "L": "U", "A": 0, "C": 2},
                "impact": ["L", "A"],
            },
            {
                "row": "legal or procedural change",
                "event": "legal_or_procedural_change",
                "compatibility": None,
                "after": {"E": 2, "L": "U", "A": 0, "C": "U"},
                "impact": ["L", "A", "C"],
            },
            {
                "row": "authority expiry",
                "event": "authority_expiry",
                "compatibility": None,
                "after": {"E": 2, "L": 2, "A": 0, "C": 2},
                "impact": ["A"],
            },
            {
                "row": "contestability degradation",
                "event": "contestability_degradation",
                "compatibility": None,
                "after": {"E": 2, "L": 2, "A": 2, "C": 0},
                "impact": ["C"],
            },
            {
                "row": "dependency change",
                "event": "dependency_change",
                "compatibility": None,
                "after": {"E": "U", "L": 2, "A": "U", "C": 2},
                "impact": ["E", "A"],
            },
            {
                "row": "presentation-only change",
                "event": "presentation_only_change",
                "compatibility": None,
                "after": before,
                "impact": [],
            },
            {
                "row": "source integrity failure",
                "event": "source_integrity_failure",
                "compatibility": None,
                "after": {"E": 0, "L": 2, "A": "U", "C": 2},
                "impact": ["E", "A"],
            },
            {
                "row": "challenge with new evidence",
                "event": "challenge_with_new_evidence",
                "compatibility": None,
                "after": {"E": "U", "L": 2, "A": "U", "C": 2},
                "impact": ["E", "A"],
            },
        ]

        for case in examples:
            with self.subTest(row=case["row"]):
                after, impact = apply_event(
                    before, case["event"], case["compatibility"]
                )
                self.assertEqual(after, case["after"])
                self.assertEqual(impact, case["impact"])

    def test_content_change_other_than_reason_keeps_contestability(self):
        before = {"E": 2, "L": 2, "A": 2, "C": 2}
        after, impact = apply_event(before, "content_value_change")
        self.assertEqual(after, {"E": "U", "L": 2, "A": "U", "C": 2})
        self.assertEqual(impact, ["E", "A"])

    def test_use_escalation_unknown_compatibility_reassesses_conditional_dimensions(self):
        before = {"E": 2, "L": 2, "A": 2, "C": 2}
        after, impact = apply_event(before, "use_escalation")
        self.assertEqual(after, {"E": "U", "L": "U", "A": 0, "C": "U"})
        self.assertEqual(impact, ["E", "L", "A", "C"])

    def test_use_escalation_missing_or_none_compatibility_reassesses_dimension(self):
        before = {"E": 2, "L": 2, "A": 2, "C": 2}
        cases = [
            (None, {"E", "L", "C"}),
            ({}, {"E", "L", "C"}),
            ({"E": None, "L": True, "C": True}, {"E"}),
            ({"E": True, "L": None, "C": True}, {"L"}),
            ({"E": True, "L": True, "C": None}, {"C"}),
        ]
        for compatibility, unresolved in cases:
            after, impact = apply_event(before, "use_escalation", compatibility)
            expected = {"E": 2, "L": 2, "A": 0, "C": 2}
            for dim in unresolved:
                expected[dim] = "U"
            expected_impact = [dim for dim in ("E", "L", "A", "C")
                               if dim == "A" or dim in unresolved]
            with self.subTest(compatibility=compatibility):
                self.assertEqual(after, expected)
                self.assertEqual(impact, expected_impact)

    def test_apply_event_does_not_mutate_input(self):
        before = {"E": 2, "L": 2, "A": 2, "C": 2}
        original = dict(before)
        apply_event(before, "authority_expiry")
        self.assertEqual(before, original)


class PermitGateWorkedExamples(unittest.TestCase):
    def test_each_use_level_passes_at_its_exact_threshold(self):
        for level, threshold_state in DEFAULT_THRESHOLDS.items():
            with self.subTest(use_level=level):
                self.assertTrue(permit(threshold_state, level, DEFAULT_THRESHOLDS))

    def test_unresolved_state_never_passes(self):
        for level in DEFAULT_THRESHOLDS:
            for dim in ("E", "L", "A", "C"):
                state = dict(DEFAULT_THRESHOLDS[level])
                state[dim] = "U"
                with self.subTest(use_level=level, dimension=dim):
                    self.assertFalse(permit(state, level, DEFAULT_THRESHOLDS))

    def test_below_threshold_fails_each_numeric_dimension(self):
        for level, threshold_state in DEFAULT_THRESHOLDS.items():
            for dim, minimum in threshold_state.items():
                if minimum == 0:
                    continue
                state = dict(threshold_state)
                state[dim] = minimum - 1
                with self.subTest(use_level=level, dimension=dim):
                    self.assertFalse(permit(state, level, DEFAULT_THRESHOLDS))

    def test_unknown_use_level_and_incomplete_state_fail_closed(self):
        state = {"E": 2, "L": 2, "A": 2, "C": 2}
        self.assertFalse(permit(state, "P5", DEFAULT_THRESHOLDS))
        self.assertFalse(permit({"E": 2}, "P1", DEFAULT_THRESHOLDS))

    def test_invalid_numeric_state_fails_closed(self):
        state = {"E": 3, "L": 2, "A": 2, "C": 2}
        self.assertFalse(permit(state, "P1", DEFAULT_THRESHOLDS))


if __name__ == "__main__":
    unittest.main(verbosity=2)
