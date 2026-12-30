"""Sweep the declared event profiles over seeds 1 through 30."""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

from scenario_generation import generate_transitions

ROOT = Path(__file__).resolve().parent
SPEC_PATH = ROOT / "transition_spec.json"
CSV_COLUMNS = (
    "profile",
    "seed",
    "material_events",
    "selective_actions",
    "universal_actions",
    "reduction_vs_universal",
)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("profile_sweep"))
    args = parser.parse_args()

    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    profiles = list(spec["event_sampling"]["profiles"])
    results: list[dict[str, object]] = []
    reductions_by_profile: dict[str, list[float]] = {profile: [] for profile in profiles}

    for profile in profiles:
        for seed in range(1, 31):
            # Generate each run in memory with the same sampler as run_scenario.py.
            rows = generate_transitions(10_000, seed, profile, spec)
            material_events = sum(
                row["event"] != "presentation_only_change" for row in rows
            )
            selective_actions = sum(int(row["selective_review_actions"]) for row in rows)
            universal_actions = sum(int(row["universal_review_actions"]) for row in rows)
            reduction = (
                (universal_actions - selective_actions) / universal_actions
                if universal_actions
                else 0.0
            )
            reductions_by_profile[profile].append(reduction)
            results.append(
                {
                    "profile": profile,
                    "seed": seed,
                    "material_events": material_events,
                    "selective_actions": selective_actions,
                    "universal_actions": universal_actions,
                    "reduction_vs_universal": reduction,
                }
            )

    args.out.mkdir(parents=True, exist_ok=True)
    with (args.out / "sweep_results.csv").open(
        "w", newline="", encoding="utf-8-sig"
    ) as stream:
        writer = csv.DictWriter(stream, fieldnames=CSV_COLUMNS)
        writer.writeheader()
        writer.writerows(results)

    summary = {
        "transitions_per_run": 10_000,
        "seed_start": 1,
        "seed_end": 30,
        "runs_per_profile": 30,
        "reduction_metric": "(universal_actions - selective_actions) / universal_actions",
        "profiles": {
            profile: {
                "mean_reduction_vs_universal": sum(values) / len(values),
                "min_reduction_vs_universal": min(values),
                "max_reduction_vs_universal": max(values),
            }
            for profile, values in reductions_by_profile.items()
        },
    }
    (args.out / "sweep_summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    print(json.dumps(summary, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
