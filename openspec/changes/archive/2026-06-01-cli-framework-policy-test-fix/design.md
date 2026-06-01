# Design: CLI Framework Policy Test Fix

---

## Decision

Keep `repo.changed-scope.paths` in the bounded Cyclopts pilot and fix the stale proof surface
forward. The authoritative pilot set remains `.config/tooling/repo/cli_framework.toml`; the
command-plane registry proves the executable binding, while the policy loader tests prove the TOML
default projection that downstream checks import.

## Rationale

The hosted failure did not indicate a registry or runtime behavior regression. It showed that a
policy-loader snapshot test duplicated the pilot tuple and was outside the focused local test set
used for the migration closeout. Updating that snapshot is correct, but the durable lesson is that
future pilot-set edits need a local validation group that includes:

- the policy loader snapshot,
- the CLI framework policy interface checks,
- the command-plane Cyclopts pilot registration checks,
- the migrated command's behavior tests.

This keeps the existing policy owner and checker structure intact instead of adding a second
Cyclopts migration authority.

## Tradeoffs

- This does not remove the snapshot assertion, because it is useful coverage for policy default
  loading and stable ordering.
- This does not add a new generic test-discovery mechanism. The immediate defect is closed by
  including the exact failed test in the repair validation; broader changed-test selection remains a
  separate proof-lane concern.
