---
id: DEC-011-single-command-plane-and-directive-driven-convergence
kind: DEC
status: accepted
owner: architecture-committee
date: 2026-04-21
decision_version: 1.2
decision_changed: 2026-05-13
record_reviewed: 2026-05-13
summary: Converge the repository onto one public root CLI, retire the former root script tree, and enforce that end state through tracked directives plus runtime control-plane propagation.
supersedes:
superseded_by:
links:
  - docs/decisions/dec/accepted/dec-009-worktree-first-local-collaboration-and-gitlab-projection.md
  - docs/decisions/dec/accepted/dec-010-whole-repo-structural-compression-and-reuse-first-execution.md
  - docs/operations/blueprint/bp-025-kernel-convergence-and-residue-erasure.md
  - rules/agents/directives/active.md
  - docs/_meta/agent_directives/command_plane_convergence.json
---

# DEC-011: Single Command Plane and Directive-Driven Convergence

- **Decision Makers**: Architecture Committee | Repository Steward
- **Status**: Accepted
- **Decision Date**: 2026-04-21
- **Decision Version**: 1.2
- **Decision Change Date**: 2026-05-13
- **Record Review Date**: 2026-05-13
- **Scope**: Command plane | Collaboration runtime | Whole-repo convergence
- **Reference map**: [DEC Index](../dec-index.md)

Reference maps:

- [ADR Index](../../adr/README.md)
- [OpenSpec Change Workflow](../../../../openspec/changes/README.md)

---

## Context

Kernel-convergence work proved that reducing root script count is not the real optimization target.
The actual problem is architectural: the repository still exposes too many public command surfaces,
too many wrapper-centered invocation patterns, and too many duplicated proofs that mirror those
surfaces.

As long as the former script tree remains a public command plane, local refactors only redistribute
residue. They do not erase it. The repository therefore needs one sharper ruling: public command
authority must collapse onto one root CLI, while the former script tree is retired instead of
preserved as a second semantic source.

Because multi-agent work is active, this decision also cannot remain narrative-only. It must
propagate into the local control plane so already-running agents contract their work toward the new
end state instead of continuing to stabilize residue.

---

## Decision

- The repository has exactly one public command plane: `di-effect`.
- The command registry and composition authority live under `packages/di-effect-cli`.
- The former root script tree is not a public API surface and must not be reintroduced as a
  compatibility, projection, or migration surface.
- `tests/unit/di_effect_tooling/repo/commands/` is proof residue tied to the same projection family
  and must shrink with it.
- Do not preserve noncanonical aliases, wrapper shims, or public direct-module command guidance to
  avoid migration cost.
- Governed work must contract toward the end state automatically through a tracked directive plus a
  runtime control-plane projection.
- Active agents must advertise the current directive revision in heartbeat state, and governed task
  work must carry compaction metadata aligned to the directive before lease acquisition.

---

## Consequences

### Positive

- Command authority becomes unambiguous for humans, agents, and automation.
- Wrapper-preservation stops being an acceptable default for command-surface changes.
- Runtime control-plane state can now show whether active work is aligned or drifting.
- Current work contracts toward the target architecture instead of preserving local residues.

### Negative

- Existing root-script invocation habits break at the command-plane boundary instead of receiving
  noncanonical aliases.
- Some tasks will pick up directive-driven metadata automatically during creation, update, or lease.
- Any workflow that still assumes root scripts are public authority will need explicit convergence
  work.

### Neutral

- This decision does not change worktree-first collaboration or GitLab projection policy.

---

## Alternatives Considered

| Alternative                                                 | Pros                        | Cons                                                                      | Why Rejected                                          |
| ----------------------------------------------------------- | --------------------------- | ------------------------------------------------------------------------- | ----------------------------------------------------- |
| Keep reducing root script file count locally                | Lower immediate disruption  | Leaves public command authority fragmented                                | Optimizes projection topology instead of architecture |
| Preserve noncanonical aliases while introducing `di-effect` | Easier short-term migration | Doubles the public surface and preserves mental residue                   | User explicitly rejected compatibility theater        |
| Keep the decision in docs only                              | Low implementation cost     | Already-running agents do not automatically contract toward the end state | Fails the runtime propagation requirement             |

---

## Implementation Notes

- Track the decision in `rules/agents/directives/active.md` and
  `docs/_meta/agent_directives/command_plane_convergence.json`.
- Project the active directive into `var/tools/control_plane/directive.json`.
- Stamp heartbeat files with `directive_id` and `directive_revision`.
- Auto-seed governed tasks with compaction metadata for `repo.command_plane`.
- Refuse residual directive drift at lease-acquire time for governed tasks.
- Keep public examples, docs, and checks on `di-effect`; do not add transitional command aliases or
  root-script projections.

---

## Related

- DECs: [DEC Index](../dec-index.md); related files:
  `dec-009-worktree-first-local-collaboration-and-gitlab-projection.md`,
  `dec-010-whole-repo-structural-compression-and-reuse-first-execution.md`
- Rules: [rules/agents/directives/active.md](../../../../rules/agents/directives/active.md)
- Runtime directive: `../../../_meta/agent_directives/command_plane_convergence.json`

---

## Decision Change Ledger

| Version | Date       | Change Class | Authority Delta                                                                   | Impact                                                                | Evidence                                                                                         |
| ------- | ---------- | ------------ | --------------------------------------------------------------------------------- | --------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| 1.2     | 2026-05-13 | Mechanized   | Mechanize command-plane post-create re-entry through the target worktree runtime. | Binds the ruling to enforcement, generated surfaces, or proof.        | packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/post_create/control_plane.py |
| 1.1     | 2026-05-03 | Clarified    | Record completed root script tree retirement                                      | Narrows interpretation without expanding decision authority.          | [Decision](#decision) + [Consequences](#consequences)                                            |
| 1.0     | 2026-04-21 | Accepted     | Initial version                                                                   | Establishes initial tooling/process authority for the declared scope. | [Context](#context) + [Decision](#decision)                                                      |
