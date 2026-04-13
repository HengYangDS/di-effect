# Design: Add explicit universal gate execution mode

## Context

The universal gate already solves routing:

1. normalize changed paths
1. resolve them to one or more claims
1. select proof sets by stage and scope
1. emit a deterministic plan

The remaining gap is execution handoff. Today, that plan is informative but not yet directly usable
as a fast-fail entrypoint unless the caller manually re-runs each proof leaf.

At the same time, recent changes explicitly kept hook and CI mirrors observe-only. That boundary is
still correct. The next step should not silently convert every mirror caller into a blocking lane.

______________________________________________________________________

## Decisions

1. Add explicit execution, not implicit execution.
   `run_universal_gate --execute` becomes the opt-in surface; default invocation remains observe.
1. Delegate, do not reinterpret.
   The gate executes the exact proof-set commands already declared in `system/archive/kernel_registry_bootstrap_snapshot_2026_04_08.toml`.
1. Fail fast on the first proof error.
   The compiled lane is deterministic and should surface the earliest failing proof immediately.
1. Record proof execution separately from plan compilation.
   Telemetry keeps plan, proof-command, and run verdicts distinct.
1. Do not change hook, CI, or agent-profile defaults in this change.
   Those entrypoints can adopt `--execute` later under explicit contract changes.

______________________________________________________________________

## Verification

- `openspec validate --changes`
- `python -m pytest --no-cov tests/unit/scripts/test_run_universal_gate.py`
- `python -m scripts.run.run_universal_gate --stage commit --execute system/archive/kernel_registry_bootstrap_snapshot_2026_04_08.toml`
