---
subject: di-effect:decision:single-command-plane-and-directive-driven-convergence
role: decision
state: canonical
decision_id: DR-0048
decision_status: superseded
date: 2026-04-21
relations:
  current_owner:
    - ../../.ethos/profile.toml
    - ../../AGENTS.md
  superseded_by: DR-0049
  formerly: DEC-011
  restored_from: 3bdc6e80e:docs/decisions/dec/accepted/dec-011-single-command-plane-and-directive-driven-convergence.md
---

# DR-0048: Single Command Plane and Directive-Driven Convergence

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

- **Decision Makers**: Architecture Committee | Repository Steward
- **Decision Version**: 1.2
- **Scope**: Command plane | Collaboration runtime | Whole-repo convergence
- **Reference map**: [DEC Index](README.md)

Reference maps:

- [ADR Index](README.md)
- OpenSpec Change Workflow

---

## Context

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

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

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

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

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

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

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

| Alternative                                                 | Pros                        | Cons                                                                      | Why Rejected                                          |
| ----------------------------------------------------------- | --------------------------- | ------------------------------------------------------------------------- | ----------------------------------------------------- |
| Keep reducing root script file count locally                | Lower immediate disruption  | Leaves public command authority fragmented                                | Optimizes projection topology instead of architecture |
| Preserve noncanonical aliases while introducing `di-effect` | Easier short-term migration | Doubles the public surface and preserves mental residue                   | User explicitly rejected compatibility theater        |
| Keep the decision in docs only                              | Low implementation cost     | Already-running agents do not automatically contract toward the end state | Fails the runtime propagation requirement             |

---

## Implementation Notes

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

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

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

- DECs: [DEC Index](README.md); related files:
  `dr-0046-worktree-first-local-collaboration-and-gitlab-projection.md`,
  `dr-0047-whole-repo-structural-compression-and-reuse-first-execution.md`
- Rules: rules/agents/directives/active.md
- Runtime directive: `../../../_meta/agent_directives/command_plane_convergence.json`

---

## Decision Change Ledger

> Superseded by [DR-0049](dr-0049-repository-governance-by-ethos.md) on 2026-11-14. This record no
> longer governs.

| Version | Date       | Change Class | Authority Delta                                                                   | Impact                                                                | Evidence                                                                                         |
| ------- | ---------- | ------------ | --------------------------------------------------------------------------------- | --------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------ |
| 1.2     | 2026-05-13 | Mechanized   | Mechanize command-plane post-create re-entry through the target worktree runtime. | Binds the ruling to enforcement, generated surfaces, or proof.        | packages/di-effect-tooling/src/di_effect_tooling/repo/task_worktree/post_create/control_plane.py |
| 1.1     | 2026-05-03 | Clarified    | Record completed root script tree retirement                                      | Narrows interpretation without expanding decision authority.          | [Decision](#decision) + [Consequences](#consequences)                                            |
| 1.0     | 2026-04-21 | Accepted     | Initial version                                                                   | Establishes initial tooling/process authority for the declared scope. | [Context](#context) + [Decision](#decision)                                                      |
