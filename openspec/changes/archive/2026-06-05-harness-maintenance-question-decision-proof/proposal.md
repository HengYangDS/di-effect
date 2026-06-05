# Proposal: harness-maintenance-question-decision-proof

---

## Why

The harness map now tracks unresolved maintenance questions as a queue, but a question can move to
`decided` without machine-readable decision proof. That leaves a gap between "not unresolved" and
"auditable decision." The strongest current example is `strong-claim-chronicle-evidence`: the
repository already has completion-claim behavior and OpenSpec text requiring Chronicle-backed
publication completion, but the harness queue still treats the question as unresolved.

## What Changes

In scope:

- Require decided maintenance questions to carry `decision_date` and repository-local `proof_refs`.
- Validate decided question dates and proof refs in the agent-harness doctor.
- Project decided question proof metadata through the read-only status report.
- Mark `strong-claim-chronicle-evidence` as decided with completion-claim implementation, test, and
  OpenSpec proof refs.

Out of scope:

- Changing completion-claim readiness semantics.
- Creating runtime tickets, schedules, or mutations for maintenance questions.
- Treating decided maintenance questions as residue.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-harness-maintenance-question-decision-proof;
  reuse=extend; change=decided maintenance questions must carry decision proof in the harness map
  and status projection

---

## Impact

- Affected code/tests:

  - `docs/_meta/agent_harness_surface_map.json`
  - `docs/studies/dossiers/agent-harness-surface-map.md`
  - `openspec/specs/agent-surface-contracts/spec.md`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/row_content.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/surfaces/governance/agent_harness/status_report.py
    ```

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

  - Status JSON projects optional `decision_date` and `proof_refs` for decided maintenance
    questions.
  - The real harness status keeps total maintenance questions at 3 and reduces unresolved
    maintenance questions from 3 to 2.
