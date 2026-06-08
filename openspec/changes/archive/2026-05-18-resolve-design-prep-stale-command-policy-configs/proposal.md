# Proposal: resolve-design-prep-stale-command-policy-configs

---

## Why

The retained design-prep config-policy queue still includes several paths whose variants are not
future design material; they are stale command/policy snapshots. They point back to removed
`scripts` flows, older module names, YouTrack compatibility-provider setup, or weakened current lint
and guide contracts.

Closing only those exact paths reduces queue noise while preserving the remaining config-policy
entries that may contain useful future design facts.

---

## What Changes

In scope:

- Reject retained `.config/env/tools/README.md` as stale scripts/MCP/YouTrack env guidance.
- Reject retained `.config/tooling/repo/agent_guide_contract.toml` because it removes current Tao,
  directive, py36, command-plane, and alias-shell guardrails.
- Reject retained `.config/tooling/repo/cli_config.toml` because it narrows current runtime-support
  entrypoint coverage.
- Reject retained `.config/tooling/repo/lint_gates.toml` because it restores scripts-era scopes and
  weakens current quality inventory policy.
- Reject retained `.config/tooling/repo/module_dependency_contracts.toml` because it describes
  obsolete flat modules instead of the current repo runtime graph.
- Reject retained `.config/tooling/repo/work_tracking.toml` because it reintroduces YouTrack as an
  allowed compatibility provider and removes current MCP profile routing.
- Record the decision boundary in the design-prep terminal absorption note.

Out of scope:

- Changing current command-plane, lint, CLI, module-dependency, or work-tracking behavior.
- Resolving config deltas that may still contain design value, such as DocOS rebalance thresholds,
  document uniqueness exceptions, BP-030 repo-root target metadata, repo-meta vocabulary material,
  or OpenSpec capability alias fields.
- Mutating or deleting the retained design-prep worktree.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=design-prep-stale-command-policy-configs; reuse=extend;
  change=tracked design-prep exact-path decisions close stale command-policy config paths;
  facet:lifecycle=runtime; facet:surface=config,policy,agent

---

## Impact

- Affected docs/config:

  - `.config/tooling/repo/design_prep_resolutions.toml`
  - `docs/operations/closeout/design-prep-terminal-absorption.md`

- Interfaces, migrations, or operational risks:

  - Decisions only affect design-prep terminal accounting.
  - The retained design-prep worktree remains read-only.
  - Current policy behavior is unchanged.
