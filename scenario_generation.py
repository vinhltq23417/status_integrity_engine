"""Shared seeded transition sampling used by the runner and profile sweep."""

from __future__ import annotations

import json
import random
from pathlib import Path
from typing import Any

from engine import apply_event


def json_state(state: dict[str, Any]) -> str:
    return json.dumps(state, sort_keys=True, separators=(",", ":"))


def build_transition(
    event: str,
    spec: dict[str, Any],
    rng: random.Random,
    subtype: str | None = None,
) -> dict[str, Any]:
    dimensions = spec["dimensions"]
    state_before = {dim: rng.choice(["U", 0, 1, 2]) for dim in dimensions}
    support_compatibility: dict[str, bool] = {}
    if event == "use_escalation":
        support_compatibility = {
            dim: bool(rng.getrandbits(1)) for dim in ("E", "L", "C")
        }

    if event == "material_content_change":
        event = subtype or rng.choice(spec["events"]["material_content_change"]["subtypes"])

    state_after, impact = apply_event(
        state_before, event, support_compatibility=support_compatibility
    )
    universal = list(dimensions) if event != "presentation_only_change" else []
    return {
        "event": event,
        "event_subtype": subtype or "",
        "support_compatibility": json.dumps(support_compatibility, sort_keys=True),
        "state_before": json_state(state_before),
        "state_after": json_state(state_after),
        "rule_impact_dimensions": ";".join(impact),
        "selective_policy_review": ";".join(impact),
        "universal_reset_review": ";".join(universal),
        "selective_review_actions": len(impact),
        "universal_review_actions": len(universal),
    }


def generate_transitions(
    n: int,
    seed: int,
    profile: str,
    spec: dict[str, Any],
) -> list[dict[str, Any]]:
    """Generate transitions with the runner's seeded sampling sequence."""
    if n < 1:
        raise ValueError("n must be at least 1")
    profiles = spec["event_sampling"]["profiles"]
    if profile not in profiles:
        raise ValueError(f"unknown event profile: {profile}")

    rng = random.Random(seed)
    dimensions = spec["dimensions"]
    event_names = list(spec["events"])
    profile_weights = profiles[profile]
    if set(profile_weights) != set(event_names):
        raise ValueError(f"profile {profile!r} does not cover every declared event")

    rows = []
    for transition_id in range(1, n + 1):
        # Keep rng.choice for uniform so the default seeded stream is unchanged.
        if profile == "uniform":
            event = rng.choice(event_names)
        else:
            event = rng.choices(
                event_names,
                weights=[profile_weights[name] for name in event_names],
                k=1,
            )[0]
        subtype = None
        if event == "material_content_change":
            subtype = rng.choice(spec["events"][event]["subtypes"])
        row = build_transition(event, spec, rng, subtype=subtype)
        row["transition_id"] = transition_id
        rows.append(row)
    return rows
