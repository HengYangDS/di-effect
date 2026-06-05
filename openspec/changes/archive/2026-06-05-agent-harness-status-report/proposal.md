# Proposal: agent-harness-status-report

---

## Why

The harness surface map now tracks closed and open residue, but an agent still has to read the map,
dossier, OpenSpec requirements, and governance checker behavior separately to answer one practical
question: what is the current harness status?

The next useful closure is a read-only generated status projection that derives from the
machine-readable map and repository path facts. It should make open residue explicit without
treating open residue as a command failure, and it should keep the map as descriptive metadata
rather than promoting the report into a new authority.

---

## What Changes

In scope:

- Add a pure report builder for agent harness status derived from
  `docs/_meta/agent_harness_surface_map.json`.
- Add `di-effect repo check governance agent-harness-status`.
- Support a concise human report and a `--json` machine report.
- Include authority refs, surface counts, residue counts, open residue next actions, and map
  validation issues.
- Mark `generated-harness-status-report` residue closed with proof refs.

Out of scope:

- Writing runtime state or generated report files.
- Creating a harness score, lifecycle authority, or provider integration.
- Closing the external vocabulary drift guard.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-harness-status-report; reuse=extend; change=agent harness
  governance exposes a read-only generated status projection over the machine map and residue
  ledger; facet:surface=cli,schema; facet:consumer=agent

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/status_report.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/agent_harness/status_report.py
    ```

  - Path:

    ```text
    packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/extensions/agent_harness.json
    ```

  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness_status_report.py
    ```

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/governance/test_agent_harness.py`
  - `docs/_meta/agent_harness_surface_map.json`
  - `docs/studies/dossiers/agent-harness-surface-map.md`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - Adds one read-only public command-plane command.
  - Does not mutate repository or runtime `var/**` state.
  - Returns non-zero only when the source map is invalid or unreadable.
