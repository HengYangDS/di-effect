# Design: CLI Cyclopts OpenSpec Diff Delta Leaves

---

## Decision

`repo.openspec.check.live-spec-diff` and `repo.openspec.check.spec-deltas` are migrated as bounded
Cyclopts leaves while preserving their existing runtime owners:

- command parsing belongs to the Cyclopts adapter;
- host-env reexec control forwarding stays in `openspec_spec.cli._control`;
- live spec diff inspection stays in `live_spec_diff.py`;
- changed-surface aggregation and spec-delta validation stay in the existing OpenSpec
  changed-surface runtime helpers.

Both commands remain read-only gates. Each migrated callback prepares a repository runtime namespace
through `prepare_cyclopts_callback_args`, then reattaches `--config`, `--config-section`, and
`--log-json` through the existing `attach_control_args` helper before invoking `_run`.

## Pilot Authority

The pilot set grows only by the two remaining OpenSpec diff/delta check commands. Existing pilot
entries stay owned by the command-plane reader and CLI framework checker rather than ad hoc
path-derived scripts.

## Verification Boundary

Focused proof covers:

- the Cyclopts public app contract for `live_spec_diff.py` and `spec_deltas.py`;
- unchanged live-spec no-change skip and diff issue behavior;
- unchanged spec-delta no-change, no-code, success, missing-delta, and validation-failure behavior;
- unchanged command-plane config/log forwarding into host-env reexec argv;
- command-plane registry help and `cyclopts_app` kind checks;
- CLI framework policy loader and interface snapshots.
