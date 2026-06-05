# Proposal: harness-external-mechanism-coverage

---

## Why

The harness map now records external analogues such as OpenSpec upstream, Spec Kit, Superpowers, and
MCP with bounded mechanism facets, but the status report still projects them only as individual
rows. That makes the broad-harness claim harder to inspect because readers cannot see which external
mechanisms are covered across analogues or where those mechanisms project into repo-local surfaces.

---

## What Changes

In scope:

- Derive an `external_mechanism_coverage` summary from `external_reference_models`.
- Include the external mechanism facet count in the JSON and human-readable status summary.
- Keep the projection read-only and derived from the existing harness map.

Out of scope:

- Adding a new external-reference authority source.
- Fetching external references during validation or status rendering.
- Changing the harness map row schema.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=harness-external-mechanism-coverage; reuse=extend; change=agent
  harness status reports project external mechanism coverage across analogue rows while preserving
  repo-local authority boundaries; facet:surface=cli; facet:consumer=agent;
  facet:authority=repo-local; facet:lifecycle=runtime,validation

---

## Impact

- Affected code:

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/status_report.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/agent_harness/status_report.py
    ```

- Validation:

  - focused agent harness status report tests
  - focused agent harness CLI tests
  - OpenSpec validation
  - docs and policy gates
