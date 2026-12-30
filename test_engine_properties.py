"""Exhaustive finite-state properties for the transition engine."""

from __future__ import annotations

import itertools
import json
import unittest
from pathlib import Path

from engine import DEFAULT_THRESHOLDS, apply_event, permit

ROOT = Path(__file__).resolve().parent
SPEC = json.loads((ROOT / "transition_spec.json").read_text(encoding="utf-8"))
DIMENSIONS = tuple(SPEC["dimensions"])
VALUES = ("U", 0, 1, 2)
ALL_STATES = [dict(zip(DIMENSIONS, values)) for values in itertools.product(VALUES, repeat=4)]


def event_cases():
    for event, rule in SPEC["events"].items():
        if event == "material_content_change":
            for subtype in rule["subtypes"]:
                yield subtype, None
        elif event == "use_escalation":
            for values in itertools.product((False, True), repeat=3):
                yield event, dict(zip(("E", "L", "C"), values))
        else:
            yield event, None


class EnginePropertyTests(unittest.TestCase):
    def test_named_event_profiles_cover_every_event_with_positive_weights(self):
        profiles = SPEC["event_sampling"]["profiles"]
        self.assertEqual(set(profiles), {"uniform", "legal_heavy", "material_heavy"})
        event_names = set(SPEC["events"])
        for profile_name, weights in profiles.items():
            with self.subTest(profile=profile_name):
                self.assertEqual(set(weights), event_names)
                self.assertTrue(all(isinstance(weight, (int, float)) and weight > 0
                                    for weight in weights.values()))

    def test_exhaustive_gate_against_independent_oracle(self):
        # This table is an inline oracle; it deliberately does not call permit.
        oracle_thresholds = {
            "P1": {"E": 1, "L": 1, "A": 1, "C": 0},
            "P2": {"E": 1, "L": 2, "A": 2, "C": 1},
            "P3": {"E": 2, "L": 2, "A": 2, "C": 2},
            "P4": {"E": 2, "L": 2, "A": 2, "C": 2},
        }
        self.assertEqual(len(ALL_STATES), 4**4)
        for state in ALL_STATES:
            for level, required in oracle_thresholds.items():
                expected = all(
                    state[dim] != "U" and state[dim] >= required[dim]
                    for dim in DIMENSIONS
                )
                with self.subTest(state=state, use_level=level):
                    self.assertEqual(permit(state, level, DEFAULT_THRESHOLDS), expected)

    def test_frame_property_for_every_state_and_event_case(self):
        for state in ALL_STATES:
            for event, compatibility in event_cases():
                new_state, impact = apply_event(state, event, compatibility)
                impacted = set(impact)
                for dim in DIMENSIONS:
                    if dim not in impacted:
                        with self.subTest(state=state, event=event, dimension=dim):
                            self.assertEqual(new_state[dim], state[dim])

    def test_events_never_create_numeric_sufficiency(self):
        for state in ALL_STATES:
            for event, compatibility in event_cases():
                new_state, _ = apply_event(state, event, compatibility)
                for dim in DIMENSIONS:
                    # Table 5 allows a known-invalid 0 to become U when a
                    # later event makes the relation unresolved; neither is an upgrade.
                    allowed = {"U", 0, state[dim]}
                    with self.subTest(state=state, event=event, dimension=dim):
                        self.assertIn(new_state[dim], allowed)

    def test_idempotence_for_every_state_and_event_case(self):
        for state in ALL_STATES:
            for event, compatibility in event_cases():
                after_once, impact_once = apply_event(state, event, compatibility)
                after_twice, impact_twice = apply_event(
                    after_once, event, compatibility
                )
                with self.subTest(state=state, event=event):
                    self.assertEqual(after_twice, after_once)
                    self.assertEqual(impact_twice, impact_once)

    def test_spec_consistency_for_every_event_case_and_threshold(self):
        self.assertEqual(DEFAULT_THRESHOLDS, SPEC["use_thresholds"])
        before = {dim: 2 for dim in DIMENSIONS}

        for event, rule in SPEC["events"].items():
            if event == "material_content_change":
                cases = [(subtype, None) for subtype in rule["subtypes"]]
            elif event == "use_escalation":
                cases = [
                    (event, dict(zip(("E", "L", "C"), values)))
                    for values in itertools.product((False, True), repeat=3)
                ]
            else:
                cases = [(event, None)]

            for case_event, compatibility in cases:
                if event == "material_content_change":
                    expected_impact = set(rule["impact"])
                    expected_impact.update(
                        rule.get("additional_impact", {}).get(case_event, [])
                    )
                    updates = dict(SPEC["state_updates"][event])
                    conditional = updates.pop("conditional", {})
                    updates.update(conditional.get(case_event, {}))
                elif event == "use_escalation":
                    expected_impact = set(rule["fixed_impact"])
                    updates = {
                        dim: value
                        for dim, value in SPEC["state_updates"][event].items()
                        if dim != "conditional"
                    }
                    for dim, compatible in compatibility.items():
                        if compatible is not True:
                            expected_impact.add(dim)
                            updates[dim] = SPEC["state_updates"][event]["conditional"][dim]
                else:
                    expected_impact = set(rule["impact"])
                    updates = dict(SPEC["state_updates"][event])

                expected_state = dict(before)
                expected_state.update(updates)
                actual_state, actual_impact = apply_event(
                    before, case_event, compatibility
                )
                with self.subTest(event=event, case_event=case_event, compatibility=compatibility):
                    self.assertEqual(actual_state, expected_state)
                    self.assertEqual(set(actual_impact), expected_impact)


if __name__ == "__main__":
    unittest.main(verbosity=2)
