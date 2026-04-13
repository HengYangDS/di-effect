# Tasks: Normalize OpenSpec Routing History

______________________________________________________________________

## Status

- State: archived
- Progress: 10/10 completed
- Last Updated: 2026-03-25

______________________________________________________________________

## Completed Work

- Added optional historical alias parsing to the live boundary-doc taxonomy helpers.
- Published archived-only `Historical Aliases` metadata in the live `agentic`, `governance`, and `quality` boundary docs.
- Normalized archived alias routes in derived routing-signal output while keeping missing `via=` history explicit.
- Updated OpenSpec guidance and focused tests for alias parsing, collision checks, and report output.

______________________________________________________________________

## Change Preparation

- [x] 0.1 Confirm proposal scope and out-of-scope boundaries.
- [x] 0.2 Confirm capability routing metadata and delta spec coverage.
- [x] 0.3 Confirm design decisions and the official-vs-local boundary.

______________________________________________________________________

## Implementation

- [x] 1.1 Extend the live taxonomy helper to read optional historical route aliases without weakening canonical sub-capability parsing.
- [x] 1.2 Add historical alias metadata to the affected live boundary docs and keep canonical routing labels unchanged.
- [x] 1.3 Update routing-signal generation to normalize archived aliases and separately report entries with no `via=` metadata.
- [x] 1.4 Update OpenSpec docs or workflow references so maintainers understand the historical-alias contract and coverage limitations.
- [x] 1.5 Add or update focused unit tests for alias parsing, routing-signal normalization, and report output.

______________________________________________________________________

## Validation

- [x] 2.1 Run targeted OpenSpec validation, repo-local checks, routing-signal generation, and focused unit tests.
- [x] 2.2 Update task status and evidence after verification.

______________________________________________________________________

## Validation Evidence

- `python -m scripts.checks.check_openspec_change_completeness`
- `openspec validate --changes`
- `python -m scripts.checks.check_spec_deltas`
- `python -m scripts.maintenance.generate_openspec_routing_signals --output-json var/artifacts/openspec/routing_signals.alias.json --output-markdown var/artifacts/openspec/routing_signals.alias.md`
- `python -m pytest tests/unit/di_effect_tooling/test_openspec_taxonomy.py tests/unit/di_effect_tooling/test_openspec_change_routing.py tests/unit/scripts/test_generate_openspec_routing_signals.py tests/unit/scripts/test_check_spec_deltas.py --cov-fail-under=0`
- Routing-signal summary: `resolved_entries=17`, `alias_normalized_entries=3`, `entries_without_via=5`, `unresolved_routes=0`
