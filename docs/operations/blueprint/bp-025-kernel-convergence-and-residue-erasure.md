# Kernel Convergence and Residue Erasure

- **Status**: Active
- **Last Updated**: 2026-04-12

## Purpose

Define the destructive migration waves that converge the repository from the current mixed
control-plane state to the accepted subject-transition kernel.

This blueprint is the execution companion to
[ADR-039 Unified Subject-Transition Kernel and Docker-First Local Persistence](../../adr/accepted/adr-039-unified-subject-transition-kernel-and-docker-first-local-persistence.md).

______________________________________________________________________

## Current Execution Status

The command-kernel convergence pre-work is now complete and no longer blocks the broader
subject-transition migration:

1. active source command entrypoints now converge on `prepare_cli_args(...)`,
1. governed config application is factored through `apply_config(...)`,
1. `.config/tooling/repo/cli_config.toml` now names `prepare_cli_args` as the only governed
   entrypoint token, and
1. active lexical residue for the retired wrapper surface is cleared and guarded by dedicated
   residual tests.

This does not mean all migration waves are complete. It means the command-entry subset of the
kernel convergence is finished, and the remaining Tao/Subject/Transition/Chronicle work can
proceed on one active CLI authority surface.

The first package-convergence slice is now also landed:

1. `di-effect-contracts` exists as a real shared host,
1. pure task-kernel metadata and chronicle/event normalization contracts are moved out of
   `di-effect-tooling`,
1. `tooling`, `cli`, and scripts now import those contracts directly, and
1. root package inventory, package metadata policy, requirements generation, and assembly
   dependency contracts already treat `di-effect-contracts` as active surface truth, and
1. active `keep` packages are now blocked from introducing new direct dependencies on
   `fold`/`dissolve` package residue.

The first shared-adapter convergence slice is now also landed:

1. `di-effect-adapters` exists as a real shared host,
1. provider-neutral `ResourcePool`, object-store URI parsing, and payload normalization now live
   there,
1. `di-effect-db` imports those primitives instead of owning them locally, and
1. `di-effect-cloud` imports the object-store substrate instead of duplicating it locally, and
1. `db` / `cloud` remain only staging hosts for provider-specific residue.

The first transition/chronicle naming-convergence slice is now also landed:

1. Chronicle input resolution now lives under `di_effect_tooling.repo.chronicle_runtime`,
1. generic workflow parsing/coercion helpers no longer pretend to be `telemetry`,
1. active imports no longer route through `chronicle_events` or `workflow.telemetry`, and
1. active-scope legacy-term gates now block those residue names from re-entering canonical code.

The first transition-fabric convergence slice is now also landed:

1. control-plane transition to Chronicle projection now lives in
   `di_effect_tooling.repo.chronicle_runtime`,
1. Chronicle transition row to normalized event projection now also lives in the same runtime,
1. universal-gate plan/run/proof Chronicle projection now also lives in the same runtime,
1. shared Chronicle path resolution for task worktrees, primary checkout recovery, and universal-gate
   default Chronicle writes now converges on `resolve_shared_chronicle_file(...)`, and
1. duplicate shells in CLI state, workflow scripts, and universal-gate Chronicle emitters are
   removed instead of maintained as parallel wrappers, and
1. the first destructive split of the oversized Chronicle runtime module is now landed: shared
   constants, loading, and input-resolution logic live behind private submodules while the public
   `di_effect_tooling.repo.chronicle_runtime` surface remains stable, and
1. the second destructive split of the same runtime module is now also landed: transition/proof/run
   projection logic and transition normalization logic live behind
   `_chronicle_runtime_projection` and `_chronicle_runtime_normalization`, leaving
   `di_effect_tooling.repo.chronicle_runtime` as a thin public facade instead of an implementation
   bucket.

The current task-continuity convergence slice is now also landed:

1. `transition_capsule` is the only semantic continuity kernel shared by handoff JSON, rollout
   checkpoints, execution-registry rows, and task-state projection,
1. execution-registry persistence is compacted so mirrored `handoff_next_action` /
   `handoff_updated` residue is no longer written as durable facts,
1. task-state projection now keeps only the durable JSON locator plus the resolved capsule instead
   of caching legacy mirror fields as independent state,
1. `handoff_ref` is removed from active durable surfaces and survives only as a legacy read adapter,
1. explicit `handoff_json_ref`, legacy `handoff_ref`, and derived default-path fallback now resolve
   through one shared contract helper reused by CLI state, execution-registry reads, and Chronicle
   normalization, and
1. `handoff_json_ref` remains the only durable handoff locator because the active agents runtime may
   be externalized through `AGENTS_DIR`, so the handoff artifact path is not always derivable from a
   repo-relative default layout alone.

The current runtime-locator convergence slice is now also landed:

1. control-plane checkout-root, shared state-root, and agents runtime-root resolution now converge
   on `di_effect_tooling.repo.control_plane_runtime`,
1. CLI path layout now delegates to that shared runtime kernel instead of re-implementing private
   locator semantics, and
1. Chronicle default primary-root resolution now uses the same shared state-root semantics, so
   locator behavior no longer splits across CLI, execution registry, and Chronicle surfaces, and
1. bootstrap role-matrix default output is expressed as a runtime-relative token instead of a
   baked-in `var/tools/agents/...` literal, so the default surface follows the shared runtime kernel
   rather than a stale repo-path assumption.

The current hygiene-convergence slice is now also landed:

1. task/integration/submit branch naming now converges on one shared low-level kernel in
   `di_effect_tooling.repo._branch_naming_common`, while role-specific branch constraints remain
   explicit at the surface,
1. the oversized MCP command surface is now split into a command-facing `di_effect_tooling.mcp.cli`
   shell plus a private `_mcp_cli_internal` implementation module, while the legacy monkeypatch and
   compatibility surface on `cli` remains stable for tests and local operators,
1. repo-relative path normalization now converges on
   `normalize_slash_path(...)`, `normalize_rel_path(...)`, and `normalize_repo_path(...)` instead of
   being reimplemented as local helpers across policy, governance, and DocOS surfaces,
1. mapping-helper governance is now clean on the active surface; direct TOML fixture writes are
   removed from current tooling tests and canonical test helpers remain the only active path,
1. public/private alias shim residue is cleared from active scoring, sync, dashboard, and reporting
   flows, so canonical helper names are imported and used directly instead of being hidden behind
   private aliases, and
1. BOM and line-ending hygiene remains left-shifted through the canonical `check_bom` gate, which is
   currently green after the latest convergence sweep.

______________________________________________________________________

## Target State

The repository converges on:

`Tao + Subject + Transition + Chronicle`

with:

1. `git worktree` for local parallel mutation,
1. OpenSpec for normative change authoring,
1. Temporal for durable transition execution,
1. Docker-first runtime and local persistence,
1. GitLab for remote projection and rebuild assistance,
1. no fixed seat ontology, and
1. no `YouTrack`-centric canonical flow.

______________________________________________________________________

## Full Landing Program

`Tao system` complete landing is broader than package convergence.

It requires six linked closures, executed in order:

1. `tao` closure: one objective function and constitution govern all lower mechanisms.
1. `subject` closure: every active mechanism family resolves to one owner surface.
1. `transition` closure: planning, mutation, proof, and orchestration converge on one governed
   transition fabric.
1. `chronicle` closure: judged execution emits once to Chronicle; logs, ledgers, dashboards, and
   reports are projections only.
1. `evolution` closure: Chronicle evidence can force compaction, left-shift, exception expiry, and
   kernel self-repair.
1. `surface` closure: the physical repository layout converges toward the semantic kernel with
   minimum residue.

This blueprint mainly governs closures `3` through `6`, but it must remain aligned with
[BP-023](./bp-023-claim-centric-living-system-blueprint.md), which defines the semantic kernel
itself.

______________________________________________________________________

## Current Full-Landing Status

| Closure      | Status  | Meaning                                                                                                           |
| ------------ | ------- | ----------------------------------------------------------------------------------------------------------------- |
| `tao`        | active  | `system/tao.md` and ADR-039 already define the governing source                                                   |
| `subject`    | partial | pivots and owner maps exist, but physical package/doc/workflow convergence is incomplete                          |
| `transition` | partial | worktrees, OpenSpec, universal gate, and Temporal exist but are not yet one fully unified fabric                  |
| `chronicle`  | partial | Chronicle is active truth and naming is converging, but fallback traces and split execution fabrics still survive |
| `evolution`  | partial | discovery/tuning loops exist, but automated compaction pressure is still too weak                                 |
| `surface`    | partial | package and doc convergence has started, but staging shells and residue remain                                    |

______________________________________________________________________

## Residue To Remove Or Demote

1. fixed seat counts as architecture truth,
1. `YouTrack` as canonical work-tracking authority,
1. the former bootstrap registry as a historical carry-over that must leave the active root and
   remain only in archive,
1. generated views marked as canonical truth,
1. hand-maintained repeated explanation documents,
1. repeated helper and adapter implementations that should be extracted or merged.

______________________________________________________________________

## Migration Waves

### Wave 1: Architectural Authority Reset

1. Accept ADR-039.
1. Rewrite agent coordination around worktrees, leases, dynamic workers, and GitLab projection.
1. Reframe Docker-first runtime around containerized persistence for repo-owned canonical services.
1. Mark `YouTrack` and fixed seats as residue instead of architecture truth.

### Wave 2: Kernel Execution Convergence

1. Remove the active-root bootstrap registry surface and keep only the archived historical snapshot.
1. Promote `system/pivots.toml` to the sole machine kernel registry.
1. Converge `telemetry` and `chronicle` naming and storage interfaces.
1. Introduce explicit `Subject`, `reuse_decision`, and `compaction_required` fields into the
   governed transition contract.
1. Converge repo mutation paths so worktree execution, OpenSpec lifecycle, universal-gate planning,
   and Temporal runtime stop behaving like partially independent fabrics.

### Wave 2 Progress Snapshot

1. command-entry convergence and lexical residue erasure are complete as of 2026-04-10.
1. the canonical pivot surface now has an explicit code owner in
   `governance_kernel/pivots.py`, plus a tracked `system/pivot.schema.json` contract.
1. `system/pivots.toml` promotion is active but not yet fully complete because broader
   transition/chronicle convergence still remains.
1. module-level `telemetry`/`chronicle` naming convergence and the first shared transition-fabric
   runtime slice are landed, but Temporal-backed execution convergence remains open.
1. governed transition contract enrichment remains open.

### Wave 3: Collaboration Runtime Convergence

1. Keep `git worktree` mandatory for tracked local parallel work.
1. Collapse seat-specific local coordination onto role labels plus leases.
1. Keep GitLab as the remote projection plane for review, CI, merge, and rebuild.
1. Remove `YouTrack`-specific orchestration and provider hard dependencies from active workflows.

### Wave 4: Duplication and Compaction Enforcement

1. Introduce duplication detection and architectural import constraints with mature tools.
1. Convert repeated code and prose patterns into shared primitives and canonical topic owners.
1. Generate compaction transitions automatically when thresholds are crossed.
1. Left-shift recurrent late failures into constructors, templates, schemas, and lint rules.

### Current Package Convergence Order

The active destructive package sequence is:

1. establish `di-effect-contracts` and move provider-neutral declaration/normalization logic out of
   `tooling`,
1. establish `di-effect-surface` as the shared invocation kernel by lifting protocol-neutral entry
   context out of `api`/`web` and leaving `cli` on the system rail,
1. extract `di-effect-adapters` from `db`/`cloud` by lifting provider-neutral adapter shells and
   placement rules into one host,
1. shrink `core`/`stdlib` around true kernel vs foundation ownership and fold thin residue
   packages aggressively, and
1. dissolve `di-effect-perf` by redistributing its content into substrate, observability, and
   adapter owners until the package disappears.

This order is mandatory. `contracts` had to land first, otherwise `surface`, `adapters`, and
capability/system packages would keep sharing unstable helper semantics through `tooling`.

______________________________________________________________________

## End-State Execution Order

The complete Tao-system landing order for active implementation is:

1. finish transition/chronicle unification so the kernel has one executable path and one judged
   fact stream; the shared transition and universal-gate Chronicle runtime slices are landed, but
   Temporal fabrics still need to collapse onto the same kernel contract;
1. finish the shared shell array by hardening `surface`, then landing `adapters`;
1. shrink `core` and `stdlib` to their true kernel/foundation ownership and fold thin residue
   packages aggressively;
1. dissolve non-subject residue buckets such as `di-effect-perf`;
1. retire `YouTrack` and any fixed-seat ontology from active collaboration runtime;
1. strengthen Chronicle-driven evolution so repeated duplicate code, duplicate docs, or repeated
   late failures automatically generate compaction work instead of lingering as residue.

### Wave 5: Runtime and Chronicle Hardening

1. Keep PostgreSQL in Docker for repo-owned canonical local runtime stacks.
1. Persist stack-owned database state under `var/tools/<stack>/`.
1. Keep JSONL exports and reports as projections only.
1. Finalize Chronicle durability and rebuild flow using local exports plus GitLab projections.

______________________________________________________________________

## Acceptance Criteria

1. A new worker can start from a worktree and capsule/chronicle refs without seat-specific
   ontology.
1. GitLab remote review and CI remain fully functional.
1. `YouTrack` can be deleted without loss of canonical workflow.
1. Repo-owned canonical PostgreSQL stacks run in Docker and recover from documented local state.
1. Repeated explanations and implementations trigger compaction instead of accumulating indefinitely.
