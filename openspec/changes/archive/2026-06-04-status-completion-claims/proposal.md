# Proposal: status-completion-claims

---

## Why

Task convergence profiles now expose typed completion claims, but the primary machine-read surface
for agents is still `di-effect control-plane status --json`. If that payload only exposes
`closeout_ready`, harness consumers can still collapse local closeout readiness and publication
completion into one implicit boolean.

---

## What Changes

In scope:

- Reuse the typed completion-claim projection for status task payloads.
- Keep the projection read-only and derived from the existing closeout plan.
- Cover the status payload shape with a focused unit test.

Out of scope:

- Changing board text rendering.
- Adding publication proof mining.
- Making completion claims blocking gates.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=status-completion-claim-projection; reuse=extend;
  change=status JSON task payloads expose the same typed completion claims as task convergence
  profiles; facet:lifecycle=runtime; facet:surface=cli; facet:consumer=agent;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `packages/di-effect-cli/src/di_effect_cli/control_plane/commands/tasking/status.py`
  - Path:

    ```text
    packages/di-effect-cli/src/di_effect_cli/control_plane/state/analysis/task/completion_claims.py
    ```

  - `tests/unit/di_effect_cli/test_control_plane_task_convergence.py`

- Interfaces, migrations, or operational risks:

  - Status JSON task objects gain an additive `completion_claims` field.
