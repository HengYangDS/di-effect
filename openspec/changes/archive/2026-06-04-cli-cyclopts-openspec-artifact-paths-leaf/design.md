# Design: CLI Cyclopts OpenSpec Artifact Paths Leaf

---

## Decision

`repo.openspec.check.artifact-paths` is migrated as a single Cyclopts leaf while preserving its
existing runtime owner:

- command parsing belongs to the Cyclopts adapter;
- host-env reexec control forwarding stays in `openspec_spec.cli._control`;
- artifact-path inspection and fingerprint cache behavior stay in the existing OpenSpec artifact
  path runtime helpers.

The command remains a read-only gate. The migrated callback prepares a repository runtime namespace
through `prepare_cyclopts_callback_args`, then reattaches `--config`, `--config-section`, and
`--log-json` through the existing `attach_control_args` helper before invoking `_run`.

## Pilot Authority

The pilot set grows only by the migrated OpenSpec artifact-path command. Existing pilot entries stay
owned by the command-plane reader and CLI framework checker rather than ad hoc path-derived scripts.

## Verification Boundary

Focused proof covers:

- the Cyclopts public app contract for `artifact_paths.py`;
- unchanged config/log forwarding into host-env reexec argv;
- owner runtime behavior and cache behavior through existing artifact-path tests;
- CLI framework policy loader and interface snapshots;
- command-plane registry help and pilot-kind checks.
