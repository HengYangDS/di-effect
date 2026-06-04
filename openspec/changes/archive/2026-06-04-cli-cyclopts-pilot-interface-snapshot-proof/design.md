# Design: CLI Cyclopts Pilot Interface Snapshot Proof

---

## Decision

The missing assertion lives in an existing focused test:

```text
tests/unit/di_effect_tooling/repo/policy/checks/cli/interface/test_framework.py
```

That file checks the loaded CLI framework policy values consumed by the interface check. Updating it
is the narrowest fix because `.config/tooling/repo/cli_framework.toml`, the policy-loader snapshot,
registry binding tests, command-plane Cyclopts pilot tests, help contract, and smoke proof are
already synchronized by the prior archived change.

## Boundary

This change does not introduce a second CLI framework authority. The TOML policy remains the source
of truth, and the test is only a proof that the interface check consumes the updated authority.
