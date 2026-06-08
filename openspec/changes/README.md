# Changes

Changes are proposed modifications to the system, packaged as folders following the OpenSpec change
model.

---

## When To Create A Change

- Any behavior, contract, or workflow modification that is more than a one-line correction.
- Cross-module refactors that change ownership, dependency direction, or proof surfaces.
- Any work that benefits from explicit proposal, design, or capability delta artifacts.

---

## Structure

Each change is a folder, not a flat file:

```text
openspec/changes/<slug>/
├── .openspec.yaml              # Change metadata — schema and created date (required)
├── proposal.md                 # Why, what changes, and impacted capabilities (required)
├── tasks.md                    # Implementation checklist (required)
├── design.md                   # Technical decisions (required for cross-boundary or new-capability work)
└── specs/<capability>/spec.md  # Delta specs for changed or new capabilities
```

See [`template.md`](template.md) for detailed artifact templates and completeness requirements.

The `di-effect repo openspec check change-completeness` gate enforces that every active change
folder contains at least `.openspec.yaml`, `proposal.md`, `tasks.md`, and one delta spec under
[`openspec/specs/`](../specs/README.md) (`specs/<capability>/spec.md`).

---

## Workflow

### Quick Path

```text
/opsx:propose <slug>  →  /opsx:apply  →  di-effect repo openspec official archive <slug> --yes
```

### CLI Equivalents

```bash
di-effect repo openspec official new change <slug>
di-effect repo openspec official list
di-effect repo openspec official status --change <slug> --json
di-effect repo openspec official instructions proposal --change <slug> --json
di-effect repo openspec official validate --changes
di-effect repo openspec official archive <slug> --yes
di-effect repo openspec official archive <slug> --yes
di-effect repo openspec official archive <slug> --yes --skip-specs
```

The official OpenSpec archive command is the lifecycle authority. After it succeeds, run
`di-effect repo openspec archive-layout --check` and `di-effect repo openspec check live-spec-diff`
so repo-local archive shape and the live-spec scope and scenario guard stay canonical. Use
`--skip-specs` only when live specs are already synchronized or the change does not need live spec
materialization.

### Agent SDD Closeout Loop

Use this sequence for tracked SDD/OpenSpec work:

1. Start from the primary checkout on `dev`.
2. Create or reuse one linked `task/*` worktree before editing tracked files.
3. Create one active OpenSpec change folder with proposal, tasks, and delta spec.
4. Implement inside the task worktree and keep `tasks.md` checkboxes aligned with real progress.
5. Run focused proof for the touched surface.
6. Run OpenSpec gates from the task worktree:

   ```bash
   di-effect repo openspec check change-completeness
   di-effect repo openspec check spec-deltas
   di-effect repo openspec check live-spec-diff
   di-effect repo openspec check artifact-paths
   openspec validate <change-slug> --strict
   ```

7. Run the read-only control-plane audit when the change touches OpenSpec workflow, audit schema,
   lifecycle, facet, validation, or closeout guidance:

   ```bash
   di-effect repo openspec control-plane-audit
   ```

   The audit must remain evidence only. A review row is not mutation authority; fix or retain it
   through an explicit OpenSpec change.

8. Mark `tasks.md` complete only after implementation and proof are complete.
9. Archive with the official lifecycle command:

   ```bash
   di-effect repo openspec official archive <change-slug> --yes --skip-specs
   ```

   Use `--skip-specs` only when the live spec was already updated in the same task worktree.

10. Re-run post-archive OpenSpec gates. A post-archive `change-completeness` advisory about pending
    archive paths is expected before the commit lands; errors are not expected.
11. Commit from the task worktree. If hooks rewrite files, review, stage, and commit again.
12. Close out from the primary checkout:

    ```bash
    di-effect repo task-branch closeout task/<task-id> --delete
    ```

13. Verify local closeout:

    ```bash
    git branch --list 'task/<task-id>'
    git worktree prune --dry-run
    git status --short --branch
    ```

14. For a multi-phase SDD/OpenSpec batch, repeat steps 1-13 for each phase. After the final phase
    closes out, run a batch-level local closure pass:

    ```bash
    di-effect repo task-branch audit-closeout
    di-effect repo cleanup worktree-residue
    git branch --list 'task/openspec-*'
    git worktree list --porcelain | grep -A2 -B1 'task/openspec' || true
    git worktree prune --dry-run
    git status --short --branch
    ```

    Completed OpenSpec task ids should no longer appear as `task/openspec-*` branches or linked
    worktrees after their closeout. `di-effect repo cleanup worktree-residue --apply` is only for
    safe empty non-Git sibling residue reported by the dry-run; it is not authority to retire real
    worktrees.

Do not delete unrelated dirty worktrees, handoff worktrees, retained experiment worktrees, or
task branches outside the completed task id as part of cleanup. Treat them as separate local state
unless a dedicated closeout or preservation command owns them.

---

## Official Vs Repo-Local Layers

Use official OpenSpec surfaces first:

- `di-effect repo openspec official new change <slug>`
- `di-effect repo openspec official status --change <slug> --json`
- `di-effect repo openspec official instructions <artifact> --change <slug> --json`
- `di-effect repo openspec official validate --changes` or
  `di-effect repo openspec official validate --specs`
- `di-effect repo openspec official archive <slug>`
- `di-effect repo openspec official update`

Repository-local layers are additive only:

- [`openspec/config.yaml`](../config.yaml) adds project context and generation rules.
- [`openspec/schemas/di-effect-spec-driven/schema.yaml`][schema-di-effect-spec-driven] customizes
  templates and instructions without replacing OpenSpec lifecycle semantics.
- [`change_completeness.py`][implementation-change-completeness] adds repository policy on direct
  capability routing, active dynamic facet coverage validation, `subject=` / `reuse=` proposal
  metadata, `design.md` requirements for new capabilities, and synchronized `tasks.md` status lines.
- [`taxonomy_check.py`][implementation-taxonomy-check] verifies that the published taxonomy overview
  in [`openspec/specs/README.md`](../specs/README.md) matches the live capability specs instead of
  drifting as a second hand-maintained map.
- [`artifact_paths.py`][implementation-artifact-paths] rejects noncanonical path residue or invented
  status trees.
- [`layout.py`][implementation-archive-layout] cleans up historical archive residue; it does not
  replace `di-effect repo openspec official archive <slug>` as the lifecycle authority.
- [`official.py`][implementation-official-archive] composes official OpenSpec archive semantics with
  the existing archive cleanup routines so repo-local archive closeout stays canonical.
- [`artifact_paths.py`][implementation-active-change-artifact-paths] rejects fileless active-change
  shell directories in the current checkout when workspace residue makes
  `di-effect repo openspec official list` look active while Git still reports a clean tree; it does
  not redefine official lifecycle semantics.

Do not create a second workflow dialect around these local checks. They extend the official artifact
graph; they do not replace it.

---

## Shared Skill Integration

The tracked shared OpenSpec action layer lives under:

- [`skills/openspec-change-propose/SKILL.md`][skill-openspec-propose]
- [`skills/openspec-change-apply/SKILL.md`](../../skills/openspec-change-apply/SKILL.md)
- [`skills/openspec-change-archive/SKILL.md`][skill-openspec-archive]
- [`skills/openspec-change-explore/SKILL.md`][skill-openspec-explore]

These skills are agent-agnostic. The repository-specific extension layer lives under
[`skills/di-effect-openspec-governance/SKILL.md`][skill-openspec-governance].

Canonical activation starts at the repo root [`AGENTS.md`](../../AGENTS.md), which points hosts to
the tracked workflow surfaces under [`rules/agents/agents.md`](../../rules/agents/agents.md),
[`skills/README.md`](../../skills/README.md), [`openspec/specs/README.md`](../specs/README.md), and
the tracked [`docs/_meta/agent_manifest.json`](../../docs/_meta/agent_manifest.json).
Vendor-specific wrapper roots are optional consumers only.

---

## Change Rules

- Active changes live directly under [`openspec/changes/`](./).
- Archived changes move to [`openspec/changes/archive/`](archive/) `<date-slug>/` on completion.
- Accepted capability specs stay under [`openspec/specs/`](../specs/README.md)
  `<capability>/spec.md`; do not add status-based layers such as `active/` or `archive/` beneath
  [`openspec/specs/`](../specs/README.md).
- Route active proposals directly to live capability names. Do not require retired `via=` metadata
  for active changes.
- Every capability bullet MUST declare `subject=` and `reuse=` metadata. Allowed reuse decisions are
  `reuse`, `extend`, `extract`, and `new`.
- Active capability bullets MUST declare `facet:<axis>=<value[,value]>` metadata that satisfies the
  tracked coverage policy in
  [`.config/tooling/repo/openspec_dynamic_facets.toml`][policy-openspec-dynamic-facets]. The tracked
  policy requires `facet:lifecycle`, `facet:surface`, and at least one authority coverage axis:
  `facet:authority`, `facet:support_status`, or `facet:backend_boundary`.
- Additional valid facet metadata may add dynamic routing context on a capability bullet, but facets
  never change ownership.
- Archived history may be reported as unresolved evidence, but active changes must not rely on
  historical aliases or retired facet encodings.
- Update `tasks.md` checkboxes as implementation progresses; `di-effect repo openspec official list`
  reads checkbox state, not the human-readable status block.
- Keep a small completed `Change Preparation` section when proposal, spec, and design scaffolding
  are already in place so CLI progress matches the real change state.
- Keep a human-readable status block in the change-local `tasks.md` so the current state is visible
  without external trackers.
- A change remains active until `di-effect repo openspec official archive <slug>` runs; do not
  invent extra status folders to represent non-active work.

---

## Writing Quality

- Faithfulness: every conclusion is backed by validation evidence.
- Clarity: lead with a concise summary, then add details.
- Style: use consistent terminology and short active sentences.

[implementation-active-change-artifact-paths]: ../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/cli/checks/artifact_paths.py
[implementation-archive-layout]: ../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/cli/archive/layout.py
[implementation-artifact-paths]: ../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/cli/checks/artifact_paths.py
[implementation-change-completeness]: ../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/cli/checks/change_completeness.py
[implementation-official-archive]: ../../packages/di-effect-tooling/src/di_effect_tooling/openspec/cli/official.py
[implementation-taxonomy-check]: ../../packages/di-effect-tooling/src/di_effect_tooling/repo/openspec_spec/cli/taxonomy/check.py
[policy-openspec-dynamic-facets]: ../../.config/tooling/repo/openspec_dynamic_facets.toml
[schema-di-effect-spec-driven]: ../schemas/di-effect-spec-driven/schema.yaml
[skill-openspec-archive]: ../../skills/openspec-change-archive/SKILL.md
[skill-openspec-explore]: ../../skills/openspec-change-explore/SKILL.md
[skill-openspec-governance]: ../../skills/di-effect-openspec-governance/SKILL.md
[skill-openspec-propose]: ../../skills/openspec-change-propose/SKILL.md
