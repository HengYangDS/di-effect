# Scripts

Repository automation and validation scripts.

- **Reference map**: [Runbook Registry](../docs/guides/reference/runbook-registry.md)

Canonical invocation forms live in
[`docs/guides/reference/runbook-registry.md`](../docs/guides/reference/runbook-registry.md). Items
without IDs are internal helpers or invoked by the policy gate (RUN-01).

Migration note (2026-03-17):

1. Some script surfaces still contain legacy control-plane naming from transitional phases.
1. Target-state contract is local-first decoupling with provider-agnostic control-plane ports.
1. During migration, prefer provider-neutral wording and route new automation through adapter ports
   rather than direct legacy task APIs.
1. Authority references:
   [`docs/operations/blueprint/bp-004-implementation-program-and-legacy-erasure.md`](../docs/operations/blueprint/bp-004-implementation-program-and-legacy-erasure.md)
   and
   [`docs/operations/blueprint/bp-007-w0-baseline-freeze-conflict-matrix.md`](../docs/operations/blueprint/bp-007-w0-baseline-freeze-conflict-matrix.md).

---

## Environment + maintenance

- [`scripts/ops/bootstrap_local_workspace.py`](ops/bootstrap_local_workspace.py) (ENV-00 / ENV-00A):
  canonical first-touch workspace bootstrap and doctor entrypoint.
- [`scripts/env/manage_host_env.py`](env/manage_host_env.py) (ENV-00B / ENV-00C / ENV-00D): create,
  validate, or resolve the single canonical host development environment.
- [`scripts/env/install_requirements.py`](env/install_requirements.py): stdlib-only lock-first
  requirements installer used by host bootstrap, CI, and Docker.
- [`scripts/env/bootstrap_env.py`](env/bootstrap_env.py) (ENV-00E): print the canonical host-env bootstrap summary by default; use `--tool legacy` or explicit compatibility tool keys (`uv` / `conda` / `poetry` / `pip`) only for constrained or package-local workflows.
- [`scripts/maintenance/clean_artifacts.py`](maintenance/clean_artifacts.py) (RUN-51): clean non-canonical artifacts (root + optional
  `--include-tools` / `--include-var`).
- [`scripts/maintenance/generate_guidelines_bundle.py`](maintenance/generate_guidelines_bundle.py): bundle
  [rules/guidelines/](../rules/guidelines/) into a single markdown artifact under
  `var/artifacts/docs/`.
- [`scripts/maintenance/normalize_var_layout.py`](maintenance/normalize_var_layout.py) (RUN-50): move non-canonical var outputs into the
  canonical layout.
- [`scripts/maintenance/normalize_openspec_archive_layout.py`](maintenance/normalize_openspec_archive_layout.py): convert legacy flat OpenSpec archive
  notes into canonical `openspec/changes/archive/<date-slug>/` directories; dry-run by default, `--apply` executes
  moves, materializes canonical archive tasks for migrated legacy entries, renames inferable
  noncanonical archive folders, rewrites stale archive-local references, and removes residual
  monthly bucket redirects.
- [`scripts/maintenance/normalize_tools_state.py`](maintenance/normalize_tools_state.py) (RUN-52): move tool state from
  [`tools/README.md`](../tools/README.md) into
  [`var/tools/`](../docs/guides/reference/repo-layout.md#var-canonical-layout).
- [`scripts/maintenance/discover_skill_opportunities.py`](maintenance/discover_skill_opportunities.py): mine runtime events (including control-plane
  event streams during migration), assumptions, and quality reports to produce a ranked skill
  evolution backlog under `var/artifacts/skills/`,
  including event text/domain hints, blocked-state friction, and dynamic-domain discovery from
  emerging path patterns. Adds cross-domain conflict penalties, cross-run novelty decay for
  persistent flat opportunities, adaptive per-domain weighting learned from sync-task outcomes,
  sync execution pressure/noise signals from `opportunity_tasks` history, and causality feedback
  (`skill-opportunity-causality.json`) for divergence-aware prioritization. Emits `confidence`,
  `novelty`, `expected_roi`, and `priority_score` for unattended scheduling, plus
  `stability_runs`/`promotion_ready` for create-action gating.
- [`scripts/maintenance/build_repo_graph_index.py`](maintenance/build_repo_graph_index.py): build a lightweight repository graph index
  (`var/artifacts/refactor/graph_index.json`) from Python AST imports/calls for cross-file
  abstraction opportunity analysis.
- [`scripts/maintenance/generate_abstraction_recommendations.py`](maintenance/generate_abstraction_recommendations.py): generate ranked substrate/IR
  unification recommendations from refactor opportunities + graph index into
  `var/artifacts/refactor/abstraction_recommendations.{json,md}`.
- [`scripts/maintenance/tune_skill_opportunity_weights.py`](maintenance/tune_skill_opportunity_weights.py): learn scoring weights weekly from
  skill-opportunity task outcomes (completion/reopen/regression) and write
  `var/artifacts/skills/opportunity_weights.json`; supports
  `--profile interactive|supervised|unattended`, consumes sync-task feedback
  (`opportunity_tasks.json` + history) and causality feedback
  (`var/evidence/*/skill-opportunity-causality.json`) for closed-loop weighting, and applies drift
  guard caps for gradual self-evolution.
- [`scripts/maintenance/tune_skill_sync_policy.py`](maintenance/tune_skill_sync_policy.py): auto-tune unattended sync thresholds
  (`min-priority-score`, `min-confidence`, `min-expected-roi`) from historical opportunity task
  outcomes and write `var/artifacts/skills/opportunity_sync_policy.json` with drift-guarded
  updates.
- [`scripts/maintenance/sync_skill_evolution_tasks.py`](maintenance/sync_skill_evolution_tasks.py): convert top-ranked skill opportunities into
  deduplicated control-plane work items (create/reopen; provider-adapter path) and emit
  `var/artifacts/skills/opportunity_tasks.json` for unattended loop tracing. Supports risk filters
  (`--min-priority-score`, `--min-confidence`, `--min-expected-roi`) to suppress noisy automation,
  `--policy-json` for learned defaults, `--apply-mode canary` for create-action canary rollouts,
  `--work-provider` for provider-adapter routing, automatic dry-run downgrade on unsupported
  providers, and decision diagnostics (`planning.skip_reasons`) for closed-loop tuning.
- [`scripts/maintenance/sync_refactor_opportunity_tasks.py`](maintenance/sync_refactor_opportunity_tasks.py): convert ranked refactor opportunities
  into provider-adapter work items (create/reopen/optional stale-close), emit
  `var/artifacts/refactor/opportunity_tasks.json`, support `--work-provider`, and automatically
  force dry-run when provider operation adapters are not available.
- [`scripts/run/run_work_tracking_dual_track_reconcile.py`](run/run_work_tracking_dual_track_reconcile.py): compare source/target provider
  work-item state during dual-track windows and emit drift reports under
  `var/artifacts/work_tracking/`.
- [`scripts/run/run_work_tracking_cutover_dry_run.py`](run/run_work_tracking_cutover_dry_run.py): run bundled cutover dry-run checks
  (control-plane lock + YouTrack channel PoC + dual-track reconcile) and emit a consolidated
  report under `var/artifacts/work_tracking/`.
- [`scripts/maintenance/auto_optimize_docs.py`](maintenance/auto_optimize_docs.py): discover Markdown/Mermaid optimization opportunities
  on changed docs, auto-apply safe normalizations + Mermaid agentic optimization, then run
  post-checks and emit a report at `var/artifacts/docs/auto-optimize/report.json`.
- [`scripts/maintenance/heal_mcp_memory_root_pollution.py`](maintenance/heal_mcp_memory_root_pollution.py): auto-heal root-level MCP memory SQLite
  pollution (`*MEMORY_DB_PATH*`, `memory.db*`) into `var/tools/mcp/memory/` and append an event to
  `var/tools/mcp/events.jsonl`.
- [`scripts/maintenance/harden_collaboration.py`](maintenance/harden_collaboration.py): discover reproducibility/collaboration hardening
  opportunities and optionally apply safe fixes (`--apply --refresh-cli-metadata`).
- [`scripts/maintenance/autonomous_evolve.py`](maintenance/autonomous_evolve.py): unattended maintenance/sync cycle; emits
  `autonomous-evolve.json` summary and `skill-opportunity-causality.json` in evidence directory to
  trace weight-delta vs ranking-delta causality for skill evolution, including persistent
  divergence alerts and auto-denoise recommendations.
- [`scripts/maintenance/run_single_agent_orchestrator.py`](maintenance/run_single_agent_orchestrator.py): execute a role-based single-agent cycle
  (`scout -> architect -> executor -> verifier -> governor -> curator`) and emit structured
  artifacts (`decision_specs.json`, `verify_report.json`, cycle report, SQLite/JSONL memory log).
  `scout` now runs refactor discovery + graph index + abstraction recommendations; `verifier`
  includes differential validation (`run_diff_validation`) before CI pipeline; `curator` includes
  memory retention maintenance.
- [`scripts/maintenance/manage_temporal_schedules.py`](maintenance/manage_temporal_schedules.py): reconcile Temporal schedules
  (`apply|status|doctor|remove`) as the sole unattended scheduling ownership path.
- [`scripts/maintenance/run_temporal_worker.py`](maintenance/run_temporal_worker.py): run Temporal command worker that executes
  submitted command workflows (`di-effect.command`) for primary command dispatch.
- [`scripts/maintenance/manage_autonomy_service.py`](maintenance/manage_autonomy_service.py): unified autonomy service control-plane for
  Temporal schedule lifecycle + host residue doctor/recover flows with consolidated runtime status
  report.
- [`scripts/maintenance/manage_autonomy_runtime.py`](maintenance/manage_autonomy_runtime.py): unified runtime control-plane with
  `--runtime auto|docker` (Docker-only runtime policy), explicit runtime state/report emission,
  host-residue doctor gates, and optional CI-emulation readiness gating (`--require-ci-emulation`)
  for `act` + `gitlab-ci-local` lanes.
- [`scripts/maintenance/autonomy_service_registry.py`](maintenance/autonomy_service_registry.py): SSOT registry for autonomy service metadata,
  managed lifecycle-governed files, and canonical state/report paths used by control-plane and
  audit tooling.
- [`scripts/maintenance/process_lifecycle.py`](maintenance/process_lifecycle.py): shared cross-platform PID liveness probe used by
  scheduler runtime and lifecycle manager to avoid stale-process false positives.
- [`scripts/maintenance/run_diff_validation.py`](maintenance/run_diff_validation.py): run changed-scope policy + changed-tests validation
  and emit `var/artifacts/autonomy/diff_validation_report.json`.
- [`scripts/maintenance/run_autonomy_foundation_rollout.py`](maintenance/run_autonomy_foundation_rollout.py): execute phased autonomy foundation rollout commands and emit
  `var/artifacts/autonomy/autonomy_foundation_rollout_report.json` (supports `--fast` and fail-fast control).
- [`scripts/maintenance/run_autonomy_full_rollout.py`](maintenance/run_autonomy_full_rollout.py): execute phased autonomy full rollout commands and emit
  `var/artifacts/autonomy/autonomy_full_rollout_report.json` (supports `--profile smoke|fast|full`
  and fail-fast control).
- [`scripts/maintenance/maintain_autonomy_memory.py`](maintenance/maintain_autonomy_memory.py): apply retention/vacuum maintenance for
  autonomy + learning memory SQLite stores and emit maintenance report.
- [`scripts/maintenance/cleanup_host_runtime_residue.py`](maintenance/cleanup_host_runtime_residue.py): centralized host residue cleanup/check for
  Windows tasks, local scheduler process/orphans, and startup registration.
- [`scripts/maintenance/audit_process_lifecycle.py`](maintenance/audit_process_lifecycle.py): audit repository process lifecycle governance
  (detached spawn/daemon/persistent loop signals), emit JSON+Markdown findings, and support
  strict failure mode for unmanaged high-severity risks.
- [`scripts/maintenance/ingest_external_knowledge.py`](maintenance/ingest_external_knowledge.py): ingest allowlisted online references into
  local learning snapshots (`var/artifacts/learning/`) and SQLite memory
  (`var/tools/autonomy/memory/learning_memory.sqlite`), driven by
  [`.config/tooling/automation/learning.toml`](../.config/tooling/automation/learning.toml) (`[learning].sources` and
  `[learning].allowlist`).

---

## Git

- [`scripts/git/create_task_worktree.py`](git/create_task_worktree.py): create or reuse the canonical task worktree while preserving the primary checkout invariant.
- [`scripts/git/audit_forbidden_remote_branches.py`](git/audit_forbidden_remote_branches.py): audit local remote-tracking refs for published `task/*` and `integration/*` residue and recommend canonical delete commands.
- [`scripts/git/audit_task_closeout.py`](git/audit_task_closeout.py): audit local `task/*` worktrees and refs by closeout state and recommend the canonical next command.
- [`scripts/git/reconcile_task_executions.py`](git/reconcile_task_executions.py): materialize missing task-execution authority for one or more local task branches.
- [`scripts/git/retire_landed_task_worktrees.py`](git/retire_landed_task_worktrees.py): retire one or more landed active task worktrees through one canonical local-only surface; clean worktrees retire directly, dirty worktrees hand off local state before source retirement.
- [`scripts/git/promote_preserved_task_worktree.py`](git/promote_preserved_task_worktree.py): restore preserved dirty task state into a productive task branch while retiring the preserved source branch.
- [`scripts/git/closeout_task_branch.py`](git/closeout_task_branch.py): explicitly close out one local task branch by composing integration with guarded retirement or ref-only archival.
- [`scripts/git/integrate_task_branch.py`](git/integrate_task_branch.py): replay one finished task branch through the dedicated local integration worktree for offline/local closure and optionally promote `master`.
- [`scripts/git/export_submit_branch.py`](git/export_submit_branch.py): replay one finished task branch through the local proof lane, materialize `submit/*`, and optionally push the remote review candidate.
- [`scripts/git/archive_task_branch_refs.py`](git/archive_task_branch_refs.py): archive one or more finished local task refs into an off-repo preservation root and optionally delete the local refs after bundle verification.
- [`scripts/git/handoff_primary_worktree.py`](git/handoff_primary_worktree.py): hand off dirty primary-checkout changes into a linked task worktree.
- [`scripts/git/fast_forward_master.py`](git/fast_forward_master.py): fast-forward a target branch from an integration branch with guardrails.
- [`scripts/git/retire_task_worktree.py`](git/retire_task_worktree.py): remove one landed clean linked task worktree and archive/delete the backing local task ref in one guarded cleanup step.
- [`scripts/git/recover_ide_shelf.py`](git/recover_ide_shelf.py): archive/apply hidden JetBrains shelf state into an explicit task worktree; supports optional `--drop-source --repair-primary` once recovery succeeds.
- [`scripts/git/setup.py`](git/setup.py): set repo git hooks and local prune defaults, then run the
  canonical workspace doctor; pass `--global-prune` to set global prune defaults.

---

## Run helpers

- [`scripts/run/run_examples.py`](run/run_examples.py) (RUN-20): core DI + orchestration + pipeline + IO + web examples.
- [`scripts/run/run_act.py`](run/run_act.py): run GitHub Actions locally via `act` (default local workflow:
  [`.config/ci/act.local.yml`](../.config/ci/act.local.yml)).
- [`scripts/run/run_gitlab_ci_local.py`](run/run_gitlab_ci_local.py): run GitLab CI locally via `gitlab-ci-local` (or `npx`
  fallback when available; default pipeline: [`.config/ci/gitlab-ci.local.yml`](../.config/ci/gitlab-ci.local.yml)).
- [`scripts/run/run_ci_emulators.py`](run/run_ci_emulators.py): unified readiness gate + executor for `act` and
  `gitlab-ci-local` lanes (`--mode check|github|gitlab|both`).
  Multi-version compatibility lane uses [`.config/ci/act.local.matrix.yml`](../.config/ci/act.local.matrix.yml) and
  [`.config/ci/gitlab-ci.local.matrix.yml`](../.config/ci/gitlab-ci.local.matrix.yml).
- [`scripts/run/run_data_platform_examples.py`](run/run_data_platform_examples.py) (RUN-21): data platform PoCs (add `--include-e2e` to
  run the quant daily E2E; use `--env-file` to load integration env; use `--evidence-tag <tag>` to
  snapshot logs in `var/evidence/<tag>/`).
- [`scripts/run/run_daily_snapshots.py`](run/run_daily_snapshots.py) (RUN-09): daily snapshot chain entrypoint. Supports optional
  `--include-work-tracking-ops-cycle` to co-schedule work-tracking reconcile/stability/snapshot
  evidence in one batch (provider overrides via
  `--work-tracking-source-provider/--work-tracking-target-provider`).
- [`scripts/run/run_tests.py`](run/run_tests.py) (RUN-10/RUN-11/RUN-15): unit + integration tests (syncs registry first;
  reports in `var/reports/tests/`).
- [`scripts/run/run_docs.py`](run/run_docs.py) (RUN-16): build Sphinx docs (outputs to `var/artifacts/docs/html/`).
- [`scripts/run/run_matrix_tests.py`](run/run_matrix_tests.py) (RUN-13): multi-Python test matrix (3.6-3.13).
- [`scripts/run/run_tox_docker_matrix.py`](run/run_tox_docker_matrix.py): enforce tox compatibility matrix in Docker across
  Python 3.6-3.13 (strict coverage policy; optional stop-on-failure/pull).
- [`scripts/run/run_changed_tests.py`](run/run_changed_tests.py) (RUN-12): run tests impacted by git diff (includes integration
  tests when examples change, enables property tests when selected).
- [`scripts/run/run_ide_apply.py`](run/run_ide_apply.py) (RUN-83): apply the tracked PyCharm template to a local IDE
  settings directory.
- [`scripts/run/run_integration_stack.py`](run/run_integration_stack.py) (RUN-40): docker-compose integration stack.
- [`scripts/run/run_integration_suite.py`](run/run_integration_suite.py) (RUN-41): bring up stack + run integration suite.
- [`scripts/run/run_policy.py`](run/run_policy.py) (RUN-01): run all policy gates.
- [`scripts/run/run_ty.py`](run/run_ty.py): run supplemental `ty check` type validation (`ty` runtime requires
  Python 3.8+; repository compatibility remains governed by py36-py313 matrix + py36 gate), with
  Python version sourced from [`pyproject.toml`](../pyproject.toml) (`[tool.ty.environment]`) and package search paths
  auto-discovered at runtime. Defaults to changed package Python files when no explicit paths are
  provided, and missing tracked default baselines are treated as zero grandfathered debt.
- [`scripts/run/run_ci_pipeline.py`](run/run_ci_pipeline.py): cross-platform local CI orchestrator
  (`--mode full|fast`, optional hosted template checks, optional `--auto-fix-cross-platform` which
  also emits `var/reports/compliance/cross-platform-compat.json`, optional
  `--auto-discover-refactor-opportunities`, optional `--auto-sync-refactor-tasks`, optional
  `--auto-discover-skill-opportunities`, and optional `--auto-sync-skill-tasks`).
- [`scripts/run/run_gitleaks_local.py`](run/run_gitleaks_local.py): run pre-commit gitleaks and optional local `.bin/gitleaks`
  JSON report generation.
- [`scripts/run/run_wsgi_service.py`](run/run_wsgi_service.py) (RUN-23/RUN-22): run WSGI example service or smoke.
- [`scripts/run/run_mutation_tests.py`](run/run_mutation_tests.py) (RUN-14): optional mutation testing (mutmut).
- [`scripts/run/run_mermaid_layout_compare.py`](run/run_mermaid_layout_compare.py): render the same Mermaid scope with two layout
  renderers (default `dagre` vs `elk`) for visual A/B comparison under
  `var/artifacts/docs/mermaid/layout-compare/`. During A/B rendering it strips inline
  `flowchart.defaultRenderer` by default, so renderer selection stays stable across repeated runs.
- [`scripts/run/run_diagram_design_workflow.py`](run/run_diagram_design_workflow.py): run a practical diagram-design workflow (LikeC4
  semantic modeling -> Mermaid generation -> candidate scoring -> best-candidate output, optional
  Mermaid layout A/B review). Also writes `var/artifacts/docs/diagram-design/SHOWCASE.md` and
  best-renderer SVGs under `var/artifacts/docs/mermaid/layout-compare/best/`, plus
  `var/artifacts/docs/diagram-design/replacement_manifest.json` mapping each selected SVG back to
  source markdown Mermaid block coordinates.
- [`scripts/run/run_agentic_mermaid_pipeline.py`](run/run_agentic_mermaid_pipeline.py): fully automated Mermaid optimization pipeline for
  real docs usage. It can run workflow generation, map source blocks from manifest, auto-apply
  per-block renderer overrides (`--apply`), run render/markdown checks, enforce CI quality gates
  (`--fail-on-pending --max-warnings 0`), and emit
  `var/artifacts/docs/diagram-design/agentic_pipeline_report.json`.
- [`scripts/run/run_agentic_mermaid_ci_gate.py`](run/run_agentic_mermaid_ci_gate.py): CI-focused fast gate that scopes Mermaid validation
  to changed markdown files and runs the agentic pipeline in dry-run quality-gate mode.

---

## Ops

- [`scripts/ops/airflow_ops.py`](ops/airflow_ops.py) (RUN-26): pause/unpause/trigger/clean Airflow DAG runs via docker
  compose.
- [`scripts/ops/cleanup_mcp_memory_processes.py`](ops/cleanup_mcp_memory_processes.py): terminate `memory-mcp`/`mcp-server-memory`
  processes that may keep stale SQLite handles (supports `--dry-run`).

---

## Checks

- [`scripts/checks/check_bom.py`](checks/check_bom.py) (SSOT-17): detect UTF-8 BOMs.
- [`scripts/checks/check_optional_dependencies.py`](checks/check_optional_dependencies.py) (RUN-04): verify optional import usage.
- [`scripts/checks/check_optional_extras.py`](checks/check_optional_extras.py) (RUN-05): enforce SSOT/MECE for optional dependency
  groups.
- [`scripts/checks/check_dependency_consistency.py`](checks/check_dependency_consistency.py) (RUN-02): enforce dependency version consistency
  across packages.
- [`scripts/checks/check_lock_platform_markers.py`](checks/check_lock_platform_markers.py): ensure platform-specific lock entries (for example
  `pywin32`) keep explicit platform markers.
- [`scripts/checks/check_ini_syntax.py`](checks/check_ini_syntax.py): validate parser-safe syntax for `.ini`/`.cfg` files.
- [`scripts/checks/check_cross_platform_compat.py`](checks/check_cross_platform_compat.py): detect cross-platform regressions in core
  workflows/docs and optionally apply safe drift fixes (`--fix`). Rules are configured in
  [`.config/ci/cross-platform-compat.toml`](../.config/ci/cross-platform-compat.toml); optional JSON report via `--report-path`.
- [`scripts/checks/check_ci_template_consistency.py`](checks/check_ci_template_consistency.py): enforce shared CI logic tokens across
  [`.config/ci/github-actions.yml.template`](../.config/ci/github-actions.yml.template) and [`.config/ci/gitlab-ci.yml.template`](../.config/ci/gitlab-ci.yml.template).
- [`scripts/checks/check_package_metadata.py`](checks/check_package_metadata.py) (RUN-03): enforce package metadata consistency
  (version/requires-python/license/readme/authors/build-system).
- [`scripts/checks/check_package_build_targets.py`](checks/check_package_build_targets.py) (RUN-08): enforce Hatch wheel build target
  consistency.
- [`scripts/checks/check_py36_compat.py`](checks/check_py36_compat.py) (RUN-06): check Python 3.6 syntax compatibility.
- [`scripts/checks/check_typevar_imports.py`](checks/check_typevar_imports.py) (SSOT-13): ensure canonical TypeVars are imported from
  `types.py`.
- [`scripts/checks/check_assembly_dependency_contracts.py`](checks/check_assembly_dependency_contracts.py) (SSOT-15): enforce assembly dependency
  contracts.
- [`scripts/checks/check_action_profile_contracts.py`](checks/check_action_profile_contracts.py): validate tracked action profile contracts.
- [`scripts/checks/check_package_import_contracts.py`](checks/check_package_import_contracts.py) (SSOT-16): ensure package code imports remain
  declared in package metadata and stay contract-permitted by assembly dependency contracts.
- [`scripts/checks/check_public_import_contracts.py`](checks/check_public_import_contracts.py): enforce canonical public import paths in
  docs/examples/Python surfaces and block deprecated compatibility module imports outside the
  semantic-identifier allowlist.
- [`scripts/checks/check_module_dependency_contracts.py`](checks/check_module_dependency_contracts.py): enforce same-assembly module dependency
  contracts using RepoOS-governed module scopes.
- [`scripts/checks/check_import_boundary_contracts.py`](checks/check_import_boundary_contracts.py): enforce typed import boundary contracts plus
  core-internal leakage and primitive-shadowing guardrails across
  `packages/tests/examples/scripts/tools`.
- [`scripts/checks/check_internal_imports.py`](checks/check_internal_imports.py): compatibility aggregate over the canonical package
  import, module dependency, and import boundary contract checks.
- [`scripts/checks/check_doc_anchors.py`](checks/check_doc_anchors.py) (SSOT-01): validate doc anchors.
- [`scripts/checks/check_doc_naming.py`](checks/check_doc_naming.py) (SSOT-02): enforce SSOT doc naming rules.
- [`scripts/checks/check_doc_registry.py`](checks/check_doc_registry.py) (SSOT-03): validate REGISTRY coverage and consistency.
- [`scripts/checks/check_doc_redirect_mapping_duplication.py`](checks/check_doc_redirect_mapping_duplication.py): ensure explicit compatibility
  mapping tables do not duplicate or conflict with [`docs/_meta/redirects.toml`](../docs/_meta/redirects.toml).
- [`scripts/checks/check_semantic_identifier_review.py`](checks/check_semantic_identifier_review.py): require reviewed semantics for vague
  Python module buckets and public identifier tokens before they become ambient repo precedent;
  compatibility-surface shims must also carry canonical import, owner, bounded sunset metadata, and
  a migration notice path plus active OpenSpec `change_slug` with matching legacy/canonical import
  coverage.
- [`scripts/checks/check_doc_native_markdown.py`](checks/check_doc_native_markdown.py): block Sphinx/MyST directives in Markdown.
- [`scripts/checks/check_guidelines_links.py`](checks/check_guidelines_links.py): flag unlinked `rules/guidelines*.md` references
  outside docs (use `--include-var` to scan var/).
- [`scripts/checks/check_adr_metadata.py`](checks/check_adr_metadata.py) (SSOT-22): validate ADR metadata against Version History.
- [`scripts/checks/check_adr_code_links.py`](checks/check_adr_code_links.py) (SSOT-22A): validate ADR/code bidirectional links.
- [`scripts/checks/check_superseded_adr_refs.py`](checks/check_superseded_adr_refs.py) (SSOT-05): flag superseded ADR references without
  annotation.
- [`scripts/checks/check_mermaid_label_len.py`](checks/check_mermaid_label_len.py) (SSOT-04): lint Mermaid labels for length.
- [`scripts/checks/check_mermaid_render.py`](checks/check_mermaid_render.py): render Mermaid blocks via mermaid-cli to validate
  syntax.
- [`scripts/checks/check_markdown_line_breaks.py`](checks/check_markdown_line_breaks.py) (SSOT-18): flag `<br>`/`</br>`, trailing `\`,
  non-canonical thematic breaks (`---`), and non-bulleted metadata blocks.
- [`scripts/checks/check_markdown_format.py`](checks/check_markdown_format.py) (SSOT-19): catch unclosed fences and malformed headings.
- [`scripts/checks/check_markdown_structure.py`](checks/check_markdown_structure.py) (SSOT-25): enforce heading hierarchy and table column
  consistency.
- [`scripts/checks/check_markdown_lint.py`](checks/check_markdown_lint.py): markdownlint-cli2 rule lint for non-SSOT Markdown.
- [`scripts/checks/check_ssot_metadata.py`](checks/check_ssot_metadata.py) (SSOT-26): require metadata blocks with Status, Last
  Updated/Date, and Reference map in SSOT docs.
- [`scripts/checks/check_root_artifacts.py`](checks/check_root_artifacts.py) (SSOT-23): guard against root artifact/state pollution
  (including root-level SQLite `*.db`/`*.db-wal`/`*.db-shm` and `*MEMORY_DB_PATH*` files).
- [`scripts/checks/check_mcp_render_contract.py`](checks/check_mcp_render_contract.py): render canonical MCP profiles and fail on
  unresolved `${...}` placeholders or non-canonical repo-local `MEMORY_DB_PATH`.
- [`scripts/checks/check_openspec_artifact_paths.py`](checks/check_openspec_artifact_paths.py): block legacy OpenSpec probe artifact paths
  and require the canonical `var/artifacts/openspec/spec_toolchain_probe.<name>.json` pattern across
  docs and CI surfaces.
- [`scripts/checks/check_tools_state.py`](checks/check_tools_state.py) (SSOT-24): guard against
  tool state under [`tools/README.md`](../tools/README.md).
- [`scripts/checks/check_var_layout.py`](checks/check_var_layout.py) (SSOT-27): guard against non-canonical entries under `var/`.
- [`scripts/checks/check_noncanonical_artifact_paths.py`](checks/check_noncanonical_artifact_paths.py) (SSOT-20): flag non-canonical artifact paths
  in docs.
- [`scripts/checks/check_pipeline_specs.py`](checks/check_pipeline_specs.py) (SSOT-21): validate example pipeline specs under strict
  policy rules.
- [`scripts/checks/check_compat_imports.py`](checks/check_compat_imports.py) (SSOT-14): validate compat usage.
- [`scripts/checks/check_compat_capability_authority.py`](checks/check_compat_capability_authority.py): block second shared compatibility implementations outside canonical authorities.
- [`scripts/checks/check_no_shims_or_deprecated.py`](checks/check_no_shims_or_deprecated.py): guard against introducing compatibility bridge/
  forwarding/obsolete-alias markers in changed lines.
- [`scripts/checks/check_require_callable.py`](checks/check_require_callable.py): require `require_callable` in adapters/plugins.
- [`scripts/checks/check_diff_coverage.py`](checks/check_diff_coverage.py) (RUN-07): diff coverage gate for changed lines (CI-only).
- [`scripts/checks/check_no_cjk.py`](checks/check_no_cjk.py) (SSOT-07): prevent unintended CJK in core files.
- [`scripts/checks/check_version_history.py`](checks/check_version_history.py) (SSOT-06): changelog/version checks.
- [`scripts/checks/validate_policy_registry.py`](checks/validate_policy_registry.py) (SSOT-11): policy registry validation.

---

## Generators + sync

- [`scripts/generate/generate_optional_requirement_groups.py`](generate/generate_optional_requirement_groups.py) (RUN-63): generate optional requirement
  groups (pydantic split).
- [`scripts/generate/generate_dev_requirements.py`](generate/generate_dev_requirements.py) (RUN-61): aggregate dev deps (package dependencies
  \+ dev tools).
- [`scripts/generate/generate_policy_appendix.py`](generate/generate_policy_appendix.py) (RUN-64): rebuild policy appendix.
- [`scripts/generate/export_policy_registry_json.py`](generate/export_policy_registry_json.py) (SSOT-12): export registry snapshot.
- [`scripts/sync/sync_tooling_lists.py`](sync/sync_tooling_lists.py) (RUN-62): sync `pytest` coverage targets, `tool.coverage.run.source`,
  `tool.mypy.{python_version,files}`, `tool.ty.environment.python-version`,
  `tool.ruff.target-version`, and `tool.ruff.lint.isort.known-first-party` from SSOT.
- [`scripts/sync/sync_ide_settings.py`](sync/sync_ide_settings.py) (SSOT-29): sync PyCharm IDE template from SSOT (default
  [`.config/ide/pycharm`](../.config/ide/pycharm/)).
- [`scripts/sync/sync_package_metadata.py`](sync/sync_package_metadata.py) (RUN-66): sync package metadata fields from
  di-effect-core.
- [`scripts/sync/sync_package_build_targets.py`](sync/sync_package_build_targets.py) (RUN-67): sync Hatch wheel build targets in package
  pyprojects.
- [`scripts/sync/sync_package_metadata_policy.py`](sync/sync_package_metadata_policy.py) (RUN-65): sync package metadata extras tables.
- [`scripts/sync/sync_mcp_pkgdata.py`](sync/sync_mcp_pkgdata.py): sync generated
  `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/mcp*.shared.json` from
  [`.config/tooling/mcp/catalog.toml`](../.config/tooling/mcp/catalog.toml).
- [`scripts/sync/sync_mcp_examples.py`](sync/sync_mcp_examples.py): sync `tools/mcp/*.example.json` from
  `packages/di-effect-tooling/src/di_effect_tooling/pkgdata/mcp/*.json`, where `mcp*.shared.json`
  is generated from [`.config/tooling/mcp/catalog.toml`](../.config/tooling/mcp/catalog.toml).
- [`scripts/sync/sync_ci_templates.py`](sync/sync_ci_templates.py): sync hosted CI files ([`.github/workflows/ci.yml`](../.github/workflows/ci.yml),
  [`.gitlab-ci.yml`](../.gitlab-ci.yml)) from `.config/ci/*.template` sources on demand.
- [`scripts/sync/update_design_doc_counts.py`](sync/update_design_doc_counts.py) (SSOT-09): update design doc line counts.

---

## Smoke helpers (env-gated)

- [`scripts/smoke/smoke_dataframe_io.py`](smoke/smoke_dataframe_io.py) (RUN-24): dataframe IO smoke.
- [`scripts/smoke/smoke_connectors.py`](smoke/smoke_connectors.py) (RUN-25): connector smoke tests.
- [`scripts/smoke/smoke_artifact_hygiene.py`](smoke/smoke_artifact_hygiene.py) (RUN-34): artifact hygiene smoke.
