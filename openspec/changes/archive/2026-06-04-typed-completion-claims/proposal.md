# Proposal: typed-completion-claims

---

## Why

Task convergence exposes start-contract readiness, owner-surface WIP state, and closeout readiness
as separate facts. That is useful for operators, but it leaves a semantic gap for agent harnesses:
"done" can accidentally collapse local closeout readiness, proof execution, integration, remote
publication, and hosted CI freshness into one untyped boolean.

TAO-aligned completion should be a judged claim over existing evidence, not a new authority. The
first useful step is to expose typed completion claims from the existing convergence profile so
agents can distinguish a locally closeout-ready task from a stronger publication-complete claim.

---

## What Changes

In scope:

- Add typed completion claims to task convergence profiles.
- Define an initial local task completion claim from existing closeout-plan readiness.
- Define an initial publication completion claim that remains not-ready until explicit publication
  proof is wired.
- Add focused unit coverage for complete closeout, missing closeout fields, and stronger
  publication residual reporting.

Out of scope:

- Creating a new harness DSL, registry, memory layer, or scoring authority.
- Blocking task closeout or lease acquisition on completion claims.
- Mining hosted CI, remote publication, or freshness evidence in this change.
- Replacing OpenSpec, transition capsules, closeout plans, or command-plane proof surfaces.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: subject=task-convergence-completion-claims; reuse=extend;
  change=task convergence profiles expose typed completion claims derived from existing closeout
  evidence so agents can distinguish local task completion from stronger publication completion;
  facet:lifecycle=runtime; facet:surface=cli; facet:consumer=agent; facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `packages/di-effect-cli/src/di_effect_cli/control_plane/state/analysis/task/convergence.py`
  - `tests/unit/di_effect_cli/test_control_plane_task_convergence.py`
  - `openspec/changes/typed-completion-claims/specs/control-plane-coordination/spec.md`

- Interfaces, migrations, or operational risks:

  - Existing convergence profile consumers receive an additional read-only field.
  - The initial publication claim is intentionally conservative and reports a residual rather than
    pretending publication proof exists.
