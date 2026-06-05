# Proposal: harness-map-row-content-contract

---

## Why

The harness map now carries the conversation coverage ledger, external reference evidence, coverage
findings, completeness tests, and residue rows that answer the broad agent-harness discussion. The
doctor validates the required ids, but several row-level content fields can still be emptied without
breaking the map contract.

That leaves too much of the "full-context coverage" claim in prose review. The map should fail
locally when evidence rows, coverage rows, or coverage references stop carrying auditable content.

---

## What Changes

In scope:

- Require map-level and external-reference dates to be valid ISO dates.
- Require external references to carry name, observed pattern, and bounded repository decision
  content.
- Require conversation constraints to include a non-empty constraint and non-empty `covered_by`
  references that point to either map fields or repository artifacts.
- Require completeness tests and coverage findings to carry non-empty human-judgment content.
- Add focused tests for the new failure modes.

Out of scope:

- No remote fetch or recrawl of external references during local validation.
- No new harness authority, lifecycle, runtime state, or generated map source.
- No change to the accepted surface-family set or residue status set.

---

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-harness-surface-map; reuse=extend; change=validate
  row-level evidence and coverage content instead of only required row ids;
  facet:surface=governance,metadata

---

## Impact

- Affected code/tests:

  - `docs/_meta/agent_harness_surface_map.json`
  - `openspec/specs/agent-surface-contracts/spec.md`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/surface_map.py
    ```

  - `tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness.py`
  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness_status_report.py
    ```

- Interfaces, migrations, or operational risks:

  - Existing valid maps continue to pass.
  - Invalid fixtures that relied on id-only rows must add row content before they can exercise
    valid-map behavior.
