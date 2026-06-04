# Design: CLI Cyclopts OpenSpec Change Completeness Leaf

---

## Decision

`repo.openspec.check.change-completeness` is migrated as a single Cyclopts leaf while preserving its
existing runtime owner:

- command parsing belongs to the Cyclopts adapter;
- host-env reexec control forwarding stays in `openspec_spec.cli._control`;
- active-change surface aggregation, workspace consistency, routing governance findings, and report
  rendering stay in the existing OpenSpec runtime helpers and local module helpers.

The command remains a read-only lifecycle gate. The migrated callback prepares a repository runtime
namespace through `prepare_cyclopts_callback_args`, then reattaches `--config`, `--config-section`,
and `--log-json` through the existing `attach_control_args` helper before invoking `_run`.

## Pilot Authority

The pilot set grows only by the migrated OpenSpec change-completeness command. Existing pilot
entries stay owned by the command-plane reader and CLI framework checker rather than ad hoc
path-derived scripts.

## Verification Boundary

Focused proof covers:

- the Cyclopts public app contract for `change_completeness.py`;
- unchanged no-active-change, clean-audit, warning, and blocking-error behavior;
- unchanged command-plane config/log forwarding into host-env reexec argv;
- command-plane registry help and `cyclopts_app` kind checks;
- CLI framework policy loader and interface snapshots.
