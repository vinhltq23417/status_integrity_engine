# Verification report

- `python -m unittest -v`: 18 tests passed.
- Gate oracle: all 256 states × four use levels.
- Transition properties: frame, no numeric sufficiency upgrade, and idempotence for all event cases and compatibility combinations.
- Spec checks: all events and content subtypes, all eight use-escalation compatibility combinations, missing/unknown compatibility, and exact threshold mapping.
- Same-seed default comparison (`20261230`): `transitions.csv`, `manual_audit_sample.csv`, and `summary.json` byte-identical after the shared-sampler refactor.
- Profile sweep: three profiles × seeds 1–30 × 10,000 transitions per run (90 runs).

The scenario profiles are rule-coverage inputs. The sweep describes results under those profiles, not real administrative incidence or field effectiveness.
