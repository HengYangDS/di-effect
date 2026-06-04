# Design: Pre-Push Agent Harness Format Selection

---

## Decision

Keep `docs/_meta/agent_harness_surface_map.json` as an explicit JSON allowlist entry, matching the
existing docs metadata JSON pattern:

- `docs/_meta/agent_manifest.json`
- `docs/_meta/catalog.json`
- `docs/_meta/decision_record_manifest.json`

Add a matching `FILE_METADATA` row in the format-selection guide generator and regenerate the guide
with `di-effect docs sync format-selection-guide`.

## Rationale

The file is a generated documentation metadata projection, not a runtime artifact and not a reason
to allow every JSON file under `docs/_meta`. An exact allowlist row preserves the existing
format-selection posture while making the new governed surface publishable.

## Validation

- Run `di-effect docs sync format-selection-guide --check`.
- Run format-selection full/changed checks.
- Run focused tests for the format-selection guide generator.
- Run docs fast, OpenSpec checks, skill proof, and fast-cached policy.
- Archive the change and rerun post-archive gates before commit.
