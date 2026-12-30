# Status Integrity transition engine

## Purpose

This package applies governance-state transition rules to versioned administrative artifacts and checks whether a declared use meets its dimension-specific thresholds. A seeded runner and profile sweep make the rule behavior inspectable across generated scenarios.

## Implemented

- Deterministic `apply_event` and `permit` functions in `engine.py`.
- Event rules for every event and material-content subtype in `transition_spec.json`.
- A conjunctive P1–P4 permit gate where unresolved `U` never passes.
- Uniform, legal-heavy, and material-heavy event-weight profiles.
- Property and specification consistency tests.
- A sweep of 10,000 transitions for each profile and seeds 1–30.

## Not implemented

- Runtime support fingerprints or complete domain-specific compatibility criteria.
- Dependency-graph propagation across downstream artifacts.
- Workflow-Stage Reset or Composite Flag comparison policies.
- Legal interpretation, real administrative records, or estimates of real event frequency.

Event profiles are scenario inputs. Results describe generated cases and do not establish field effectiveness.

## Inputs and outputs

`apply_event(state, event, support_compatibility=None)` accepts a state mapping with `E`, `L`, `A`, and `C` in `{\"U\", 0, 1, 2}`, an event name, and an optional mapping from `E`, `L`, and `C` to `True`, `False`, or unknown for `use_escalation`. It returns `(new_state, impact_dimensions)`.

`permit(state, use_level, thresholds)` accepts that state mapping, a use level such as `P1`, and a threshold mapping. It returns `True` only if every dimension meets its threshold.

`run_scenario.py` accepts `--n`, `--seed`, `--profile`, and `--out`. Profiles are `uniform` (default), `legal_heavy`, and `material_heavy`. It writes `transitions.csv`, `manual_audit_sample.csv`, `summary.json`, and `run_manifest.json`. The default is 10,000 transitions with seed `20261230`.

`sweep_profiles.py` writes `sweep_results.csv` and `sweep_summary.json`. Reduction is `(universal_actions - selective_actions) / universal_actions`.

## Engine example

```python
from engine import DEFAULT_THRESHOLDS, apply_event, permit

before = {"E": 2, "L": 2, "A": 2, "C": 2}
after, impact = apply_event(before, "content_reason_change")

print(after)
# {'E': 'U', 'L': 2, 'A': 'U', 'C': 'U'}
print(impact)
# ['E', 'A', 'C']
print(permit(after, "P3", DEFAULT_THRESHOLDS))
# False
```

## Run

Python 3.10 or later; standard library only.

```powershell
python -m unittest -v
python .\run_scenario.py --out .\outputs
python .\run_scenario.py --profile legal_heavy --out .\outputs_legal
python .\run_scenario.py --profile material_heavy --out .\outputs_material
python .\sweep_profiles.py --out .\profile_sweep
```
