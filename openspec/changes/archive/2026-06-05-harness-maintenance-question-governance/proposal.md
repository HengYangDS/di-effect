# Proposal: harness-maintenance-question-governance

---

## Why

The agent harness status report can correctly be `closed` while maintenance questions remain
`unresolved`. That distinction preserves the Tao boundary between completed residue and future
design judgment, but the current map leaves unresolved questions as prose rows without queue
metadata. A maintainer cannot tell which surface owns the question, when it was opened, or which
event should force review.

## What Changes

In scope:

- Require every harness `maintenance_questions` row to carry a declared `owner_surface`, an
  `opened_date`, a governed status, and a bounded `review_cadence`.
- Keep maintenance questions outside residue status while projecting the unresolved question count
  in the derived JSON and human status report.
- Project queue metadata in `di-effect repo check governance agent-harness-status --json` so
  downstream consumers can audit unresolved design debt without parsing prose.

Out of scope:

- Converting maintenance questions into residue.
- Introducing runtime mutation, ticket creation, or automatic scheduling.
- Making the status report `open_residue` solely because a maintenance question is unresolved.

---

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `agent-surface-contracts`: subject=agent-harness-maintenance-question-governance; reuse=extend;
  change=maintenance-question queue governance for the agent harness map and status projection

---

## Impact

- Affected code/tests:

  - `docs/_meta/agent_harness_surface_map.json`
  - `docs/studies/dossiers/agent-harness-surface-map.md`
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

  - `tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness.py`
  - Path:

    ```text
    tests/unit/di_effect_tooling/repo/policy/checks/surfaces/governance/test_agent_harness_status_report.py
    ```

  - `tests/unit/di_effect_tooling/repo/policy/checks/cli/governance/test_agent_harness.py`

- Interfaces, migrations, or operational risks:

  - Status JSON gains `summary.unresolved_maintenance_question_count`.
  - Maintenance question rows gain `owner_surface`, `opened_date`, and `review_cadence`.
  - Human status output gains an `Unresolved questions` summary row.
