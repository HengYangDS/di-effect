# Design-Prep Terminal Absorption

- **Status**: Active
- **Last Updated**: 2026-06-05
- **Reference map**: [Planning Directory](../README.md)

---

## Fact Boundary

The design-prep branch and linked worktree are no longer part of the current Git topology. Current
worktree inspection on 2026-06-05 found no `task/kernel-convergence-design-prep` branch or linked
worktree. The remaining design-prep authority is this tracked absorption account,
`.config/tooling/repo/design_prep_resolutions.toml`, the read-only report builders, and
[BP-034](../../operations/blueprint/bp-034-dual-rail-perfect-terminal-architecture.md).

The terminal slice report accounts for 455 open queued or deferred entries:

| Disposition              | Count | Terminal disposition                             |
| ------------------------ | ----: | ------------------------------------------------ |
| `queued_epoch_candidate` |   153 | queued as Python-epoch implementation candidates |
| `deferred_post_lts`      |   302 | deferred to post-LTS/backend packs               |

The terminal report remains a planning guardrail: future absorption must happen through bounded
changes, not by recreating or bulk merging the retired quarry.

---

## Terminal Model

The terminal account converts every ledger classification into a disposition:

| Ledger classification        | Disposition              | Meaning                                                             |
| ---------------------------- | ------------------------ | ------------------------------------------------------------------- |
| `absorbed_in_dev`            | `closed_absorbed`        | No further action is needed for this path.                          |
| `obsolete_or_rejected`       | `closed_rejected`        | Keep as rejection evidence; do not reintroduce.                     |
| `useful_design_fact`         | `queued_design_fact`     | Mine into tracked docs/specs only through focused OpenSpec changes. |
| `python_epoch_candidate`     | `queued_epoch_candidate` | Eligible for current epoch work, but only as small proven slices.   |
| `post_lts_deferred`          | `deferred_post_lts`      | Preserve as target evidence for a P312 follow-up epoch.             |
| `requires_review` or unknown | `manual_review_required` | Human or coordinator review is required before action.              |

This closes the unbounded-quarry problem without pretending the queued or deferred material has
already been implemented.

---

## Current-Epoch Queue

Current Python epoch absorption can only pull from `queued_design_fact` and
`queued_epoch_candidate`. Each slice needs:

1. A small OpenSpec change that names the subject and affected capabilities.
1. Code and docs together when the claim is behavioral.
1. Focused unit or policy proof.
1. Python 3.12 epoch readiness and module-layout gates before closeout.

Bulk import from design-prep material is not an allowed path.

---

## Slice Queue

Use `di-effect repo task-branch design-prep-slices` as the bounded entry point for future work. The
report groups terminal entries by disposition, top-level path, and OpenSpec requirement.

Default output excludes `closed_absorbed` and `closed_rejected`; add `--include-closed` only for
audit. Current-epoch implementation should start from slices whose action is
`open_design_fact_slice` or `open_epoch_candidate_slice`. `defer_to_post_lts_pack` remains future
epoch evidence, and `manual_review_before_slice` must be reviewed before it becomes work.

---

## Resolution Ledger

Use `di-effect repo task-branch design-prep-resolutions` to inspect tracked per-path decisions from
`.config/tooling/repo/design_prep_resolutions.toml`.

Resolution decisions let the active queue shrink without restoring or mutating the retired
design-prep worktree. Supported decisions are `absorbed`, `rejected`, `deferred_post_lts`, and
`manual_review`. Each decision must include a reason and evidence. `design-prep-terminal` applies
valid decisions after extraction-ledger classification; `design-prep-slices` then reflects the
updated terminal dispositions.

Initial rejected decisions cover stale `.aiassistant` and `examples/README.md` design-prep facts
that would regress current command-plane guidance if copied back into `dev`.

The 2026-05-18 stale-small-slice pack rejects retained `tools/*`, `conftest.py`, and generated
`var/reports` paths that would roll back current command-plane, MCP/autonomy, pytest bootstrap, or
generated-report truth. This closes those paths as accounting decisions only; it does not reject
future governed tool/runtime work.

The 2026-05-18 planning-archive pack rejects retained `docs/planning/archive/` and
`docs/planning/ecosystem/archive/` quarry paths as direct absorption candidates. Current planning
guidance already treats those archive packets as historical evidence and resolves conflicts in favor
of the active operations blueprint set, so the quarry copies stay evidence-only.

The 2026-05-18 docs-metadata stable-path decision rejects the retained
`docs/_meta/stable_paths.toml` variant because it removes the current agent directive stable paths
required by `AGENTS.md` and `rules/agents/directives/active.md`. Neighboring docs metadata paths
remain queued until their larger navigation and redirect deltas are reviewed directly.

The 2026-05-18 stale-config-small-slice pack closes five retained `.config` paths. The old
team-template role-matrix path family is already absorbed by canonical
`.config/tooling/control_plane/team/*` surfaces, while retained IDE and lint README variants point
back to retired script/alias guidance and remain rejection evidence only.

The 2026-05-18 stale-command-policy-config pack rejects six retained config-policy paths whose
design-prep variants would regress current command-plane, lint, CLI, module-dependency, or
work-tracking policy. It left DocOS rebalance thresholds, document uniqueness exceptions, repo-root
BP-030 target classification, repo meta vocabulary updates, and OpenSpec capability alias metadata
for dedicated review.

The 2026-05-18 DocOS rebalance policy slice absorbs the retained directory-shape thresholds from
`.config/tooling/docs/rebalance.toml` into the current package-owned rebalance command and tests.
Generated DocOS output is excluded from the directory profile so reports measure authored
documentation shape instead of rebuildable projection shape.

The 2026-05-18 DocOS uniqueness policy slice absorbs the retained
`.config/tooling/repo/doc_uniqueness.toml` skip-path refinement. The package-owned uniqueness
runtime now consumes the existing policy loader, normalizes code fences and link targets before
comparison, honors `min_length_ratio`, and excludes governed template families such as DolphinDB DDL
leaves from duplicate prose findings.

The 2026-05-18 package-data directory policy slice absorbs only the useful
`forbidden_dir_names = ["docs"]` design-prep delta from
`.config/tooling/repo/package_data_layout.toml`. Current release-history root-file constraints stay
authoritative; the retained variant's removal of those constraints was not copied.

The 2026-05-18 meta/root config residue closeout rejects the final six config-policy paths. The
retained repo-meta variants rename accepted control-plane vocabulary without a matching ADR/spec
transition, the retained `surface_roles.toml` deletes executable coverage taxonomy and coverage
contracts, the retained central OpenSpec capability registry edits a non-owner surface now
superseded by capability-local `capability.toml` files, and the retained repo-root layout downgrades
the current v3 parser-backed root contract while pre-admitting absent future roots and the retired
`scripts/` root.

The 2026-05-18 docs metadata-control closeout absorbs only valid `docs/_meta/collections.toml`
data-platform collection hints whose documents exist in current `dev`. It also removes a stale
missing agent collection entry. The retained `docs/_meta/redirects.toml` variant is rejected because
its bulk redirect table points mostly at absent migration-era targets.

The 2026-05-18 module name-shape policy slice absorbs the useful retained design-prep rule that
suffix-heavy library module stems should become semantic subpackages, owner slices, or role
membranes. It ports the behavior into the current module-layout checker/rules architecture, keeps
the rule targeted-only, and rejects retained `rules/lint/baselines/*` files because current lint
policy treats missing baselines as zero accepted debt.

---

## P312 Deferred Pack

`deferred_post_lts` covers target material such as Python 3.12+, Pants, Dagger, SeaTunnel,
OpenMetadata, and future data-platform or capability backend topology. Under current LTS it is
evidence only:

1. It may inform architecture and future proposal design.
1. It must not become executable current support.
1. It must not be described as active quant/data-platform runtime support.
1. It requires a governed epoch activation before implementation.

This keeps capability and governance design forward-compatible while preserving the active Python
3.12 support contract.

---

## Residue Cleanup

Sibling directory residue is handled by `di-effect repo cleanup worktree-residue`:

1. Registered Git worktrees are `protected`.
1. Unregistered Git directories are `review`.
1. Empty non-Git repo-named sibling directories with no process reference are `safe_to_delete`.
1. `--apply` removes only `safe_to_delete` entries.

This keeps coordination status short without hiding review-required state.

---

## Retirement Gate

The branch/worktree retirement state is now closed at the Git-topology level. The remaining gate is
semantic, not physical:

1. keep a current `design-prep-terminal` report available as read-only accounting;
1. move useful facts and epoch candidates into bounded OpenSpec or blueprint slices;
1. keep post-LTS material deferred and non-executable until activation;
1. keep rejected paths recorded as closed evidence;
1. do not recreate `task/kernel-convergence-design-prep` as an implementation source; and
1. close future slices through the canonical task-branch workflow.

`task/kernel-convergence-design-prep` is therefore a retired quarry whose surviving material is the
tracked ledger and blueprint account, not an active branch, worktree, or merge source.
