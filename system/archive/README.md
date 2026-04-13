# Governance Kernel Archive

This directory contains historical artifacts from the governance-kernel bootstrap phases.
These artifacts are retained for audit and reconstruction, but are no longer canonical
and must not be used for machine execution.

## Archived Artifacts

- [`profile.toml`](profile.toml): Historical subject-native planning view.
  Truth now resolves from `system/pivots.toml` and is projected into the kernel graph.
- [`exceptions.toml`](exceptions.toml): Historical central exception registry.
  Truth now resolves from the `waivers` sections in `system/pivots.toml`.
- [`inscription_ledger.toml`](inscription_ledger.toml): Historical Chronicle reflection placeholder.
  Reflection logic is integrated into `system/pivots.toml` [compiler] section.
- [`universal_gate_mvp.md`](universal_gate_mvp.md): Historical MVP design and rollout plan.
  The Universal Gate is fully landed as of 2026-04-12 (BP-026).
- [`kernel_registry_bootstrap_snapshot_2026_04_08.toml`](kernel_registry_bootstrap_snapshot_2026_04_08.toml):
  Final snapshot of the bootstrap registry before pivot-native convergence.
