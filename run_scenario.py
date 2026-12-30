#!/usr/bin/env python3
"""Generate an auditable event-coverage scenario from transition_spec.json."""

from __future__ import annotations

import argparse
import csv
import json
import random
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from scenario_generation import generate_transitions

ROOT = Path(__file__).resolve().parent
SPEC_PATH = ROOT / "transition_spec.json"


def write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    with path.open("w", newline="", encoding="utf-8-sig") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--n", type=int, default=10_000)
    parser.add_argument("--seed", type=int, default=20261230)
    parser.add_argument(
        "--profile",
        choices=("uniform", "legal_heavy", "material_heavy"),
        default="uniform",
        help="event-class weighting profile from transition_spec.json",
    )
    parser.add_argument("--out", type=Path, default=Path("outputs"))
    args = parser.parse_args()
    if args.n < 1:
        parser.error("--n must be at least 1")

    seed = args.seed
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    rows = generate_transitions(args.n, seed, args.profile, spec)

    # Keep the full output in generation order. Select a separate, reproducible
    # sample for human inspection without conditioning on the results.
    audit_rng = random.Random(seed ^ 0x5A17C0DE)
    sample_n = min(40, len(rows))
    audit_rows = sorted(audit_rng.sample(rows, sample_n), key=lambda row: row["transition_id"])

    args.out.mkdir(parents=True, exist_ok=True)
    write_csv(args.out / "transitions.csv", rows)
    write_csv(args.out / "manual_audit_sample.csv", audit_rows)

    event_counts = Counter(row["event"] for row in rows)
    selective_actions = sum(row["selective_review_actions"] for row in rows)
    universal_actions = sum(row["universal_review_actions"] for row in rows)
    summary = {
        "n_transitions": args.n,
        "seed": seed,
        "profile": args.profile,
        "event_sampling": f"{args.profile} event-class profile, including presentation-only",
        "event_counts": dict(sorted(event_counts.items())),
        "selective_review_actions": selective_actions,
        "universal_reset_review_actions": universal_actions,
        "actions_avoided_vs_universal": universal_actions - selective_actions,
        "interpretation": "Rule-coverage scenario; not an estimate of administrative incidence or field effectiveness.",
    }
    (args.out / "summary.json").write_text(
        json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8"
    )
    manifest = {
        "created_utc": datetime.now(timezone.utc).isoformat(),
        "script": Path(__file__).name,
        "specification": SPEC_PATH.name,
        "n": args.n,
        "seed": seed,
        "profile": args.profile,
        "outputs": ["transitions.csv", "manual_audit_sample.csv", "summary.json"],
    }
    (args.out / "run_manifest.json").write_text(
        json.dumps(manifest, indent=2), encoding="utf-8"
    )
    print(f"Created {args.n} event cases; seed={seed}")
    print(f"Selective review actions: {selective_actions}")
    print(f"Universal reset actions: {universal_actions}")
    print(f"Hand-audit rows: {sample_n} ({args.out / 'manual_audit_sample.csv'})")


if __name__ == "__main__":
    main()
