# Proposal: awareness-completion-claims

---

## Why

Status JSON and convergence profiles expose typed completion claims, but coordination awareness task
reports still expose only closeout booleans. Agents that consume awareness state can therefore miss
the same local-vs-publication distinction that the status surface now carries.

Publication proof also needs to remain fail-closed when Git dirty-state inspection is unavailable.
Unknown workspace cleanliness must not borrow public CI evidence.

---

## What Changes

In scope:

- Add typed completion claims to awareness task reports.
- Reuse the existing completion-claim helper.
- Treat unknown Git dirty-state inspection as a publication blocking gap.
- Add focused unit coverage.

Out of scope:

- Rendering completion claims in board text.
- Adding new completion claim types.
- Calling remote providers.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=awareness-completion-claim-projection; reuse=extend;
  change=coordination awareness task reports expose typed completion claims and publication proof
  remains fail-closed when workspace cleanliness is unknown; facet:lifecycle=runtime;
  facet:surface=cli; facet:consumer=agent; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - Path:

    ```text
    packages/di-effect-cli/src/di_effect_cli/control_plane/state/analysis/awareness/_task_reports.py
    ```

  - Path:

    ```text
    packages/di-effect-cli/src/di_effect_cli/control_plane/state/analysis/task/completion_claims.py
    ```

  - `tests/unit/di_effect_cli/test_control_plane_task_convergence.py`

- Interfaces, migrations, or operational risks:

  - Awareness task report payloads gain additive `completion_claims`.
  - Publication completion remains conservative under Git inspection failures.
