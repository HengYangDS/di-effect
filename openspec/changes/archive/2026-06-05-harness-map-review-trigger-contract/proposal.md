# Proposal: harness-map-review-trigger-contract

---

## Why

The harness map and status report now cover the core surface families, row evidence, and residue
state. The dossier still carries two important maintenance surfaces only as prose: open design
questions and review triggers for changes that should re-evaluate the harness map.

Those surfaces should be machine-readable because they are not residue, yet they decide when the
closed harness status needs renewed judgment. Keeping them only in the dossier makes repeat
long-context work depend on manual rediscovery.

---

## What Changes

In scope:

- Add machine-readable `maintenance_questions` rows to the harness surface map.
- Add machine-readable `review_triggers` rows to the harness surface map.
- Validate those rows in the read-only harness doctor.
- Project those rows and counts in the generated harness status report.
- Add focused tests for missing maintenance questions, missing review triggers, and status report
  projection.

Out of scope:

- No change to residue status semantics.
- No generated DocOS artifact.
- No new harness authority, runtime state, or external research fetch.

---

## Capabilities

### New Capabilities

- None.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-harness-maintenance-posture; reuse=extend; change=project
  maintenance questions and review triggers from the harness map; facet:surface=governance,metadata

---

## Impact

- Affected code/tests:

  - `docs/_meta/agent_harness_surface_map.json`
  - `openspec/specs/agent-surface-contracts/spec.md`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/row_content.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/status_report.py
    ```

  - `tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness.py`
  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness_status_report.py
    ```

- Interfaces, migrations, or operational risks:

  - Status remains `closed` when residue is closed and validation passes.
  - JSON status consumers receive two new read-only projection fields.
