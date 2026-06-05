# Proposal: harness-deferred-maintenance-question-proof

---

## Why

The harness map now distinguishes unresolved and decided maintenance questions, but `deferred` could
still become a soft hiding place unless it carries the next review condition and evidence. A
deferred question should mean "not now, for this recorded trigger," not "forgotten."

The remaining `generated-map-source` question is a good case: generating the harness map from
multiple sources should wait until a second governed source exists or duplicate maintenance becomes
real. That posture needs machine-readable proof and status projection.

---

## What Changes

In scope:

- Require deferred maintenance questions to carry a non-empty `revisit_trigger`.
- Require deferred maintenance questions to carry repository-local `proof_refs`.
- Project deferred maintenance question count and `revisit_trigger` through status reports.
- Mark `generated-map-source` as deferred with a concrete revisit trigger and proof refs.

Out of scope:

- Deciding the status-report artifact posture question.
- Generating the harness map from multiple sources.
- Creating a new machine-manifest authority.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=harness-deferred-maintenance-question-proof; reuse=extend;
  change=deferred maintenance questions carry revisit triggers and proof refs, and status reports
  project deferred queue posture

---

## Impact

- Affected map and dossier:

  - `docs/_meta/agent_harness_surface_map.json`
  - `docs/studies/dossiers/agent-harness-surface-map.md`

- Affected code/tests:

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
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/governance/agent_harness/status_report.py
    ```

  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness_maintenance_questions.py
    ```

  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness_status_report.py
    ```

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/governance/test_agent_harness.py`
