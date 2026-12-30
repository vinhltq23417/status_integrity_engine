"""Pure deterministic SIM DG transition and permit-gate functions."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any

DIMENSIONS = ("E", "L", "A", "C")

DEFAULT_THRESHOLDS: dict[str, dict[str, int]] = {
    "P1": {"E": 1, "L": 1, "A": 1, "C": 0},
    "P2": {"E": 1, "L": 2, "A": 2, "C": 1},
    "P3": {"E": 2, "L": 2, "A": 2, "C": 2},
    "P4": {"E": 2, "L": 2, "A": 2, "C": 2},
}


def apply_event(
    state: Mapping[str, Any],
    event: str,
    support_compatibility: Mapping[str, bool | None] | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Apply one event and return the new state plus dimensions to review.

    For use escalation, a conditional dimension is retained only when its
    support compatibility is explicitly ``True``. False, missing, or unknown
    compatibility triggers reassessment and sets that dimension to U.
    """
    missing = [dim for dim in DIMENSIONS if dim not in state]
    if missing:
        raise ValueError(f"state is missing dimensions: {', '.join(missing)}")

    new_state = dict(state)
    impacted: set[str] = set()
    compatibility = support_compatibility or {}

    def set_state(dim: str, value: Any) -> None:
        new_state[dim] = value
        impacted.add(dim)

    if event in {
        "material_content_change",
        "content_value_change",
        "content_classification_change",
        "content_reason_change",
        "content_conclusion_change",
    }:
        set_state("E", "U")
        set_state("A", "U")
        if event == "content_reason_change":
            set_state("C", "U")
    elif event == "use_escalation":
        set_state("A", 0)
        for dim in ("E", "L", "C"):
            if compatibility.get(dim) is not True:
                set_state(dim, "U")
    elif event in {"legal_or_procedural_change", "legal_change"}:
        set_state("L", "U")
        set_state("A", 0)
        set_state("C", "U")
    elif event == "authority_expiry":
        set_state("A", 0)
    elif event == "contestability_degradation":
        set_state("C", 0)
    elif event in {"dependency_change", "upstream_evidence_change"}:
        set_state("E", "U")
        set_state("A", "U")
    elif event == "presentation_only_change":
        pass
    elif event == "source_integrity_failure":
        set_state("E", 0)
        set_state("A", "U")
    elif event in {"challenge_with_new_evidence", "new_evidence_challenge"}:
        set_state("E", "U")
        set_state("A", "U")
    else:
        raise ValueError(f"unknown event: {event}")

    impact_dimensions = [dim for dim in DIMENSIONS if dim in impacted]
    return new_state, impact_dimensions


def permit(
    state: Mapping[str, Any],
    use_level: str,
    thresholds: Mapping[str, Mapping[str, int]],
) -> bool:
    """Return whether every governance dimension meets its use threshold.

    U, missing dimensions, nonnumeric states, and incomplete thresholds fail
    the conjunctive gate. Boolean values are not treated as numeric states.
    """
    if use_level not in thresholds:
        return False
    required = thresholds[use_level]
    for dim in DIMENSIONS:
        if dim not in state or dim not in required:
            return False
        value = state[dim]
        threshold = required[dim]
        if isinstance(value, bool) or not isinstance(value, int):
            return False
        if isinstance(threshold, bool) or not isinstance(threshold, int):
            return False
        if value not in (0, 1, 2) or threshold not in (0, 1, 2):
            return False
        if value < threshold:
            return False
    return True
