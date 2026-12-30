"""Check engine behavior against every declared transition-spec rule."""

from __future__ import annotations

import itertools
import json
import unittest
from pathlib import Path

from engine import DEFAULT_THRESHOLDS, apply_event

ROOT = Path(__file__).resolve().parent
SPEC = json.loads((ROOT / "transition_spec.json").read_text(encoding="utf-8"))
DIMENSIONS = SPEC["dimensions"]
INITIAL_STATE = {dimension: 2 for dimension in DIMENSIONS}


class TransitionSpecificationConformance(unittest.TestCase):
    def test_every_declared_event_and_content_subtype(self):
        events = SPEC["events"]
        state_updates = SPEC["state_updates"]
        self.assertEqual(set(events), set(state_updates))

        for event, rule in events.items():
            with self.subTest(event=event):
                if event == "material_content_change":
                    for subtype in rule["subtypes"]:
                        with self.subTest(event=event, subtype=subtype):
                            after, impact = apply_event(INITIAL_STATE, subtype)
                            expected_impact = set(rule["impact"])
                            expected_impact.update(
                                rule.get("additional_impact", {}).get(subtype, [])
                            )
                            expected_after = dict(INITIAL_STATE)
                            updates = dict(state_updates[event])
                            updates.update(
                                updates.pop("conditional", {}).get(subtype, {})
                            )
                            expected_after.update(updates)
                            self.assertEqual(
                                set(impact), expected_impact,
                                f"impact mismatch for {subtype}",
                            )
                            self.assertEqual(
                                after, expected_after,
                                f"state update mismatch for {subtype}",
                            )
                elif event == "use_escalation":
                    conditional = tuple(rule["conditional_dimensions"])
                    for values in itertools.product((False, True), repeat=len(conditional)):
                        compatibility = dict(zip(conditional, values))
                        with self.subTest(compatibility=compatibility):
                            after, impact = apply_event(
                                INITIAL_STATE,
                                event,
                                support_compatibility=compatibility,
                            )
                            expected_impact = set(rule["fixed_impact"])
                            expected_updates = {
                                key: value
                                for key, value in state_updates[event].items()
                                if key != "conditional"
                            }
                            conditional_updates = state_updates[event]["conditional"]
                            for dimension in conditional:
                                if compatibility[dimension] is not True:
                                    expected_impact.add(dimension)
                                    expected_updates[dimension] = conditional_updates[dimension]
                            expected_after = dict(INITIAL_STATE)
                            expected_after.update(expected_updates)
                            self.assertEqual(set(impact), expected_impact)
                            self.assertEqual(after, expected_after)
                else:
                    after, impact = apply_event(INITIAL_STATE, event)
                    expected_after = dict(INITIAL_STATE)
                    expected_after.update(state_updates[event])
                    self.assertEqual(set(impact), set(rule["impact"]))
                    self.assertEqual(after, expected_after)

    def test_default_thresholds_equal_specification(self):
        self.assertEqual(DEFAULT_THRESHOLDS, SPEC["use_thresholds"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
