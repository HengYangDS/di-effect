# Proposal: Terminal Contract Agent Capsule

---

## Why

The terminal architecture contract already exposes subject cards, IR families, role membranes, style
records, and hot-path proof packs. That is useful for tests, but agents still need either to open
the full terminal blueprints or inspect several runtime modules to understand the next bounded
context.

This change adds one compact capsule projection and one executable governance check. The capsule is
not a new semantic owner. It is a bounded, generated view over the existing terminal contract so
agent context can start from owner refs, allowed roots, membranes, pilots, proof refs, and explicit
non-claims.

---

## What Changes

In scope:

- Add a terminal agent capsule projection over `TerminalArchitectureContract`.
- Add validation that capsule counts and support claims stay synchronized with the contract.
- Add `di-effect repo architecture terminal-capsule` to check or write the capsule artifact.
- Add `di-effect repo check governance terminal-contract` to validate the contract, capsule, and
  active terminal-doc framework overclaim boundary.
- Register both commands through the command-plane registry extension layer.

Out of scope:

- No Pants, Dagger, Rust, Zarr, DolphinDB, or other provider activation.
- No repository-wide scanner or hidden agent memory.
- No new semantic authority beyond the existing terminal architecture contract.
- No generated capsule committed as canonical truth.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=terminal-contract-agent-capsule; reuse=extend; change=project
  the terminal architecture contract into a bounded agent capsule with owner, allowed-root, role
  membrane, style pilot, and hot-path proof-pack refs; facet:lifecycle=authoring,validation;
  facet:surface=cli,schema; facet:authority=repo-local; facet:consumer=agent,human
- `ir-governance`: subject=terminal-contract-validation-gate; reuse=extend; change=add an executable
  governance check that validates terminal contract records, capsule synchronization, and active
  terminal-doc target-framework overclaim boundaries; facet:lifecycle=validation;
  facet:surface=cli,schema; facet:authority=repo-local; facet:support_status=target-contract

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal/agent_capsule.py
    packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/cli/terminal_capsule.py
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/terminal/contract.py
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/terminal/contract.py
    packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/extensions/terminal_architecture.json
    ```

  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/architecture/runtime/test_terminal_capsule.py
    tests/unit/di_effect_tooling/repo/architecture/cli/test_terminal_capsule.py
    tests/unit/di_effect_tooling/repo/policy/checks/cli/governance/test_terminal_contract.py
    tests/unit/di_effect_cli/test_repo_commands.py
    tests/unit/di_effect_tooling/test_cli_inventory.py
    ```

- Interfaces, migrations, or operational risks:

  - New public commands are registry-backed and package-owned.
  - The capsule artifact is generated output and must not replace terminal contract rows.
  - The governance check may fail when active terminal docs overclaim target-design frameworks as
    current support.
