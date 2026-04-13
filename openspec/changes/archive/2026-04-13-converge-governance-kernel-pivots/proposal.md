# Proposal: converge-governance-kernel-pivots

______________________________________________________________________

## Why

The governance kernel currently maintains multiple overlapping source-of-truth files in the `system/` directory:

- `pivots.toml`: The new pivot-native registry.
- `profile.toml`: A legacy subject-native view.
- `exceptions.toml`: A legacy exception registry.

Maintaining these files manually leads to synchronization drift and architectural confusion. The code has already transitioned to using `pivots.toml` as the primary truth, making the other files redundant.

## What Changes

Converge all governance kernel truth into `system/pivots.toml` and implement dynamic projection for legacy consumers:

1. **Metadata Convergence**: Ensure `pivots.toml` contains all necessary metadata from `profile.toml`.
1. **Waiver Convergence**: Integrate `exceptions.toml` content into the `waivers` and `waiver` sections of `pivots.toml`.
1. **Logic Refactor**: Update `load_governance_kernel_exceptions()` to project data from `pivots.toml` instead of reading a standalone file.
1. **Residue Erasure**: Move `profile.toml` and `exceptions.toml` to `system/archive/`.
1. **Doc Alignment**: Update `system/README.md` to reflect the single-truth architecture.

### Capabilities

- `kernel`: Authoritative governance routing and policy resolution.

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=kernel; reuse=reuse; change=converge-governance-truth-sources;
  facet:lifecycle=runtime,validation; facet:surface=schema,cli;
  facet:authority=repo-local

### Impact

- **Control Plane**: Simpler management of governance rules and exceptions.
- **Maintenance**: Zero risk of drift between overlapping truth files.
- **Performance**: Reduced I/O during kernel bootstrap.

______________________________________________________________________

## Acceptance Criteria

- [ ] `system/profile.toml` and `system/exceptions.toml` are moved to `archive/`.
- [ ] `load_governance_kernel_exceptions()` returns a payload compatible with existing consumers.
- [ ] `scripts.checks.check_governance_kernel_bootstrap` passes.
- [ ] No hardcoded dependencies on the removed files remain in the codebase.
