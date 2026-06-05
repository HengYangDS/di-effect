# Proposal: agent-harness-residue-status

---

## Why

The agent harness surface map and read-only doctor now prevent narrow harness definitions, missing
canonical paths, and unbounded external authority claims. The remaining weakness is semantic drift:
the map can say one hardening slice is closed while surrounding prose or completeness answers still
describe that slice as open.

As of 2026-06-05, Chronicle-bound completion claims are implemented and closed, but the broader map
still needs a machine-readable residue ledger so future agents can distinguish accepted principles,
closed hardening slices, and remaining open work without relying on chat memory.

---

## What Changes

In scope:

- Add a machine-readable `residue_status` section to `docs/_meta/agent_harness_surface_map.json`.
- Bind each coverage finding to a residue/status row with an owner surface.
- Require closed residue rows to cite bounded proof refs that exist in the checkout.
- Require open residue rows to carry a concrete next action.
- Extend `di-effect repo check governance agent-harness` to validate residue/status consistency.
- Update the harness dossier so closed Chronicle and doctor work is not described as open residue.

Out of scope:

- Creating a new harness lifecycle, score, runtime, provider, MCP server, or task authority.
- Generating a full harness status report command in this slice.
- Rewriting external reference models or importing upstream phase gates as repository authority.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-harness-residue-status; reuse=extend; change=agent
  harness surface maps expose claim-bound residue status and the read-only doctor validates coverage
  finding, owner surface, proof ref, and next-action consistency; facet:surface=schema,cli;
  facet:consumer=agent

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    docs/_meta/agent_harness_surface_map.json
    ```

  - Path:

    ```text
    docs/studies/dossiers/agent-harness-surface-map.md
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/surface_map.py
    ```

  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness.py
    ```

  - Path:

    ```text
    openspec/specs/agent-surface-contracts/spec.md
    ```

- Interfaces, migrations, or operational risks:

  - Increments the harness map schema version.
  - Keeps the governance check read-only.
  - Does not require runtime `var/**` files to exist.
