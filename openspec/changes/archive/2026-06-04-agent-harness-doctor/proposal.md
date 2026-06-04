# Proposal: agent-harness-doctor

---

## Why

The agent harness surface map is now the bounded machine-readable inventory for broad harness
analysis. Without an executable check, the map can drift from Tao, OpenSpec, skills, MCP, control
plane, proof lanes, Chronicle, and projection surfaces.

The next useful hardening is a read-only doctor that validates the map itself. The doctor should not
create a new harness authority. It should make the existing descriptive map mechanically checkable.

---

## What Changes

In scope:

- Add `di-effect repo check governance agent-harness`.
- Validate `docs/_meta/agent_harness_surface_map.json` for schema, Tao chain, required surface
  family ids, legal Tao layers and authority axes, canonical path resolution, bounded external
  references, conversation constraints, completeness tests, and coverage findings.
- Treat `var/**` entries as runtime surface references that may be absent in a clean checkout.
- Add focused unit tests for valid and invalid map shapes.

Out of scope:

- Adding a new harness runtime, provider integration, MCP server, skill family, or host plugin.
- Requiring generated runtime state such as `var/system/chronicle.jsonl` to be committed.
- Binding completion claims to Chronicle evidence; that remains a separate control-plane slice.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-harness-doctor; reuse=extend; change=agent-facing harness
  surface maps gain a read-only governance check that validates map structure, required surface
  families, canonical paths, external-reference boundaries, and completeness-test coverage;
  facet:surface=cli,schema; facet:consumer=agent

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/surface_map.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/agent_harness/surface_map.py
    ```

  - Path:

    ```text
    packages/di-effect-cli/src/di_effect_cli/pkgdata/command_plane/registry/extensions/agent_harness.json
    ```

  - `tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness.py`
  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/governance/test_agent_harness.py`
  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - Adds a read-only public command-plane check.
  - Does not mutate repository state or runtime control-plane state.
  - Keeps runtime `var/**` references optional for clean checkout validation.
