# Proposal: agent-harness-status-fixture-research-surface

---

## Why

The agent harness status report tests build a synthetic repository surface map. The map validator
now checks the research authority declared by the harness surface map, so a fixture that omits
`docs/studies/README.md` no longer represents a valid map. That makes the status projection test
exercise the invalid-map path instead of the intended open-residue projection path.

---

## What Changes

In scope:

- Extend the status report fixture authority files with the required `docs/studies/README.md`
  research surface.
- Preserve the existing distinction between invalid source maps and valid maps with open residue.
- Add a focused spec scenario for this fixture boundary.

Out of scope:

- Changing production status report semantics.
- Changing the harness surface map schema or residue statuses.
- Promoting `docs/studies` into a new normative authority.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

None.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-harness-status-report-fixture; reuse=extend;
  change=status report fixtures include every authority path required by harness surface-map
  validation; facet:surface=schema; facet:consumer=agent

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness_status_report.py
    ```

  - `openspec/specs/agent-surface-contracts/spec.md`

- Interfaces, migrations, or operational risks:

  - Test-only fixture repair.
  - No public command, schema, or runtime behavior change.
