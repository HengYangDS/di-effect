---
subject: di-effect:decision:repository-governance-by-ethos
role: decision
state: canonical
decision_id: DR-0049
decision_status: accepted
date: 2026-11-14
relations:
  current_owner:
    - ../../.ethos/profile.toml
    - ../../AGENTS.md
  supersedes:
    - DR-0038
    - DR-0039
    - DR-0042
    - DR-0043
    - DR-0045
    - DR-0046
    - DR-0047
    - DR-0048
---

# DR-0049: Repository Governance by ETHOS

## Context

di-effect is a Python library family: a dependency-injection container with an effect algebra, and a
data-platform kit built on it. The repository also carried its own control plane. It held a
repository-ontology model, a subject-transition kernel, a task and worktree state machine, a
document registry, a decision-record toolchain, an OpenSpec gate, a policy engine, pipeline
projection, agent skills and a local command plane, all under `packages/di-effect-tooling` and the
related distributions.

Measured on 2026-11-14 at a commit that the published history does not hold (the work it belonged to
reached `dev` as `6726a0f6a`), 257,050 of 318,933 source lines and 9,912 of 13,294 tests governed
the repository itself rather than the product, and about 1,480 of the 2,144 open governance gaps sat
in trees that the repository was about to remove. That machinery was consumed only by its own gates,
hooks and pipelines, and it duplicated what ETHOS, to which the repository is already bound, owns
natively. Repairing it owner by owner kept alive code that should not exist and could not reach a
passing governance audit.

The repository owner concluded on 2026-11-14 that the repository must be derived again from what it
is for. The Change named tooling-core-runtime-convergence carried that work.

## Decision

The repository gives up its own control plane. ETHOS owns lanes and write admission, hooks, the
governance audit, formatting, proof, pipeline projection, landing and publication. OpenSpec owns
Change artifacts under its official `spec-driven` schema. uv owns Python resolution and the lock;
mise owns the toolchain and the verbs `bootstrap`, `check` and `fix`; Nox owns the sessions that
need an interpreter matrix or started services; each native check tool owns its own carrier under
`.config/checks/`.

The repository keeps the product and the declarations the base reads. That is nine distributions:
`di-effect-core`, `di-effect-stdlib`, `di-effect-adapters`, `di-effect-data`,
`di-effect-orchestration`, `di-effect-governance`, `di-effect-observability`, `di-effect-test` and
`di-effect-cli`; their examples, resource packs and tests, each with its proof in a Nox session or
an ETHOS gate. The product CLI keeps four command groups: `init`, `doctor`, `resources` and task
invocation for orchestration. Governance facts now enter the repository as an OpenSpec Change, an
ETHOS lane and an ETHOS proof, not through repository code.

The boundary between official and repository-local ownership is the substance of the decision. Where
ETHOS owns a capability, the repository does not reimplement, wrap or mirror it. Where the
repository keeps a declaration, the declaration names the consumer that reads it, as
`system/surfaces.toml` does for environment values and host executables.

## Alternatives Rejected

- Keeping the control plane and repairing it owner by owner. That was the Change's first form, and
  it keeps alive what should not exist: the machinery has no consumer beyond itself and duplicates a
  native ETHOS capability, and a repair does not remove the duplication.
- A facade, alias, forwarding module or compatibility release for a retired command or distribution.
  It would keep a second public surface and preserve the mental residue of commands that the base
  replaces. The Change states it as a non-goal.
- A local replacement for an ETHOS capability. Rebuilding the same function under a repository name
  leaves one concept with two owners and two proofs, which is the defect the decision removes.

The Change's own design also rejects mechanical substitutes inside the kept tree: interpreters
managed by uv instead of mise, a repaired Sphinx build, a hand-written pipeline job beside the
generated one, and every unproved service stack kept as documentation. Those are engineering choices
of the Change and not alternatives to this governance decision, and they need no separate record.

## Consequences and Boundary

Fourteen distributions became nine. With `di-effect-tooling` and `di-effect-contracts` went the
`di-effect` commands other than the four kept ones, the command registry, the document and decision
registries, the control plane, the policy engine, the autonomy and Temporal maintenance runtime, the
MCP projection, the agent skills and the process and git automation. `di-effect-surface`,
`di-effect-ai` and `di-effect-security` left because nothing imported them; a package returns when a
consumer needs it. The hosted documentation site and its Sphinx build left with the `docs` extra,
and documents are read as Markdown.

A contributor does the following instead of the removed commands: install the locked toolchain,
bootstrap the environment and run the checks through the three mise verbs, run the Nox sessions for
checks that need an interpreter matrix or services, read the state of the checkout and the next
command from the ETHOS status report as JSON, and describe intent in an OpenSpec Change. The
commands are stated in CONTRIBUTING.md and AGENTS.md, which are the kept entry points.

The release that carries the removal is a breaking release, 0.5.0; external users of the removed
wheels are unknown, and the changelog announces the removal instead of softening it.

The decision covers governance and repository structure only. It changes no product behavior beyond
the moves it lists, it selects no service or platform that the product integrates with, and it sets
no requirement on future product features.

## Evidence and Revisit

The kept owners of the decided facts are [`.ethos/profile.toml`](../../.ethos/profile.toml), which
binds the proof gates to ETHOS providers, [`AGENTS.md`](../../AGENTS.md) for the map and the command
the base names, [`CONTRIBUTING.md`](../../CONTRIBUTING.md) for setup, checks, conventions and the
landing rules, and [`.config/`](../../.config/mise/config.toml) for the toolchain and the check
carriers. The Change's own proposal and design carry the measured facts and the staging; an archived
Change stays under `openspec/changes/archive/`.

Checked on 2026-11-15, the tree stands against the decision as follows:

- Nine package directories exist; `di_effect_tooling`, `di_effect_contracts`, `di_effect_surface`,
  `di_effect_ai` and `di_effect_security` are absent from `packages/`, and the
  `no-removed-distribution` import contract refuses their names.
- No package other than `di-effect-cli` imports `di_effect_cli` or `di_effect_tooling`; the CLI's
  own modules are the only hits.
- The `di-effect` console script resolves to `di_effect_cli.doctor.__main__:main`, and the four kept
  command groups exist under `packages/di-effect-cli`.
- mise declares the three interpreters, the three verbs and the pinned ETHOS release; the `proof`
  table of `.ethos/profile.toml` lists nine code-correctness gates.
- `.agents/skills/`, `docs/_meta/` and `rules/` are gone; `rules/` left with task 6.1 of the Change
  on 2026-11-15. `system/surfaces.toml` stays: ETHOS reads it.

The records this record replaces lose their force with it and stay in the directory as superseded.
Each ruled on machinery that this decision retires, and none states a fact that the kept tree still
needs:

| Record  | What it ruled                                                                     |
| ------- | --------------------------------------------------------------------------------- |
| DR-0038 | A five-plane repository ontology and a projection control plane                   |
| DR-0039 | A subject-transition kernel and Docker-first local persistence as the repo kernel |
| DR-0042 | OpenSpec as the repository's own governance layer with a spec-delta gate          |
| DR-0043 | LikeC4 as the repository's architecture modeling tool, with Mermaid export gates  |
| DR-0045 | OpenSpec as the only SDD toolchain with a thin MCP bridge                         |
| DR-0046 | A repository-owned worktree, lease and control-plane collaboration runtime        |
| DR-0047 | Whole-repo structural compression as an execution posture with code targets       |
| DR-0048 | A single repository command plane with directive-driven convergence               |

Revisit if ETHOS stops owning a capability this record assigns to it, or the repository must carry a
governance function that the base cannot express and that a kept declaration cannot state.

Retire only when a kept owner states the boundary between official and repository-local ownership,
the retired machinery and its reasons, and this review trigger, and no remaining consumer needs this
record as its unique rationale.

The repository owner took the decision on 2026-11-14. The record changed as follows:

| Version | Date       | Class    | Change                                                        |
| ------- | ---------- | -------- | ------------------------------------------------------------- |
| 1.0     | 2026-11-14 | Accepted | Repository governance moves to ETHOS; eight records withdrawn |
