# Proposal: harness-status-artifact-posture-decision

---

## Why

The harness status report is valuable because it is derived from the checked machine map and live
repository path facts. Tracking that generated report as a DocOS artifact would copy the same state
into a second surface and create freshness pressure without adding a new source of truth.

The open maintenance question should therefore close with an explicit decision: keep the report as
an on-demand read-only command projection, and require a future OpenSpec change if the repository
ever needs a tracked artifact with separate ownership and freshness proof.

---

## What Changes

In scope:

- Mark `status-report-artifact-posture` as decided in the harness map and dossier.
- Record the decision that `agent-harness-status` remains an on-demand derived projection.
- Project decided maintenance question counts through JSON and human-readable status reports.
- Add OpenSpec contract text for the artifact posture decision.

Out of scope:

- Creating a tracked DocOS artifact for the generated status report.
- Changing the source map into a generated artifact.
- Changing residue status semantics.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=harness-status-artifact-posture-decision; reuse=extend;
  change=status report artifact posture is decided as on-demand derived projection, and status
  reports project decided maintenance-question posture

---

## Impact

- Affected map and dossier:

  - `docs/_meta/agent_harness_surface_map.json`
  - `docs/studies/dossiers/agent-harness-surface-map.md`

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
    tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness_status_report.py
    ```

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/governance/test_agent_harness.py`
