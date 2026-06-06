# Proposal: Surface Registry Retired Command Markers

---

## Why

The pre-push changed-tests lane found that
`di_effect_tooling.repo.policy.checks.cli.governance.policy.boundaries.retired_command_markers` was
a public helper under the policy check CLI tree but was not represented in the canonical surface
inventory. That made the helper executable-governance-owned in practice while invisible to the
surface registry closure contract.

## What Changes

- Register the retired-command marker helper as a tracked non-policy-backed policy check CLI module.
- Keep the `residue-boundary` command itself owned by the command-plane registry.
- Extend the proof-baseline contract so policy check CLI helpers under the public tree are covered
  by canonical surface inventory proof, not only direct command leaves.

## Non-Goals

- No new command surface.
- No new policy TOML authority for `residue-boundary`.
- No restructuring of residue-boundary marker patterns.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=policy-check-cli-surface-inventory; reuse=extend; change=public helper
  modules under the policy check CLI tree must stay inventoried as canonical surfaces when they are
  not direct policy-backed check entries; facet:lifecycle=validation; facet:surface=cli;
  facet:authority=repo-local
