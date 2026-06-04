# Design: CLI Cyclopts OpenSpec Capability Profiles Leaf

---

## Decision

`repo.openspec.check.capability-profiles` is migrated as a single Cyclopts leaf while preserving its
existing runtime owner:

- command parsing belongs to the Cyclopts adapter;
- host-env reexec control forwarding stays in `openspec_spec.cli._control`;
- capability-profile loading and live capability catalog validation stay in the existing OpenSpec
  runtime helpers.

The command remains a read-only gate. The migrated callback prepares a repository runtime namespace
through `prepare_cyclopts_callback_args`, then reattaches `--config`, `--config-section`, and
`--log-json` through the existing `attach_control_args` helper before invoking `_run`.

## Pilot Authority

The pilot set grows only by the migrated OpenSpec capability-profile command. Existing pilot entries
stay owned by the command-plane reader and CLI framework checker rather than ad hoc path-derived
scripts.

## Verification Boundary

Focused proof covers:

- the Cyclopts public app contract for `capability_profiles.py`;
- unchanged capability-profile success, issue, and load-error report behavior;
- command-plane registry help and `cyclopts_app` kind checks;
- CLI framework policy loader and interface snapshots.
