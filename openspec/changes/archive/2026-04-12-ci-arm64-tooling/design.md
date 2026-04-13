# Design: Converge CI arm64 tooling

______________________________________________________________________

## Context

This change only closes narrow proof-lane regressions that surfaced on a fresh hosted GitLab arm64
runner:

- the hosted `precommit` lane still assumed the wrong Taplo/bootstrap path for arm64-compatible hook
  execution;
- hosted Mermaid render launched an x86 browser binary inside the arm64 runner container and failed
  before docs-related proof steps could finish;
- generated runbook and DocOS metadata drifted after the repaired proof entrypoints changed; and
- clean hosted policy runs treated absent runtime-only repo ontology and handoff recovery artifacts
  as failures even when no upstream runtime state existed yet.

The fix needs to keep current `dev` green without introducing runner-image-specific manual setup or
loosening proof behavior once runtime source data exists.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- keep hosted GitLab arm64 proof lanes runnable from a clean runner image
- keep Mermaid render runnable in root-owned arm64 CI containers without x86 browser fallbacks
- distinguish true artifact drift from legitimate empty runtime state in hosted policy checks
- refresh generated metadata surfaces in the same tracked change so proof closure stays stable

**Non-Goals:**

- redesign proof-lane capability ownership or policy-group boundaries
- change repo ontology or handoff recovery semantics when source runtime inputs are present
- add permanent runner-image customization outside tracked repository bootstrap surfaces

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - `openspec new change ci-arm64-tooling`
  - `openspec status --change ci-arm64-tooling --json`
  - `openspec instructions <artifact> --change ci-arm64-tooling --json`
  - live capability routing through `openspec/specs/proof-lane-execution/spec.md`

- Repo-local extensions retained:

  - GitLab CI template sync through `.config/ci/gitlab-ci.yml.template` and generated
    `.gitlab-ci.yml`
  - repo-local proof entrypoints such as `scripts.run.run_taplo_local`
  - repo-local policy checkers for repo ontology and handoff recovery empty-state handling
  - derived runbook and DocOS metadata refreshes required by repository policy

- Rejected parallel workflow:

  - bypassing OpenSpec and fixing CI only through direct branch integration was rejected because the
    policy lane already fails without a tracked active change and the repair would leave no live
    requirement delta for the hosted proof behavior

______________________________________________________________________

## Decisions

- Route the normative behavior to `proof-lane-execution` only: the stable invariant is how hosted
  proof lanes bootstrap and validate on clean runners; the refreshed runbook and DocOS artifacts are
  derived impacts rather than separate owner semantics.
- Keep bootstrap logic in tracked repo surfaces instead of runner image setup: arm64 Taplo and
  repo-local tool-bin preparation stay versioned in the CI template and proof entrypoints so the
  same contract is reproducible on another clean runner.
- Route Mermaid browser bootstrap through tracked CI + script surfaces: hosted lanes install a
  system Chromium path and the render checker injects root-safe Puppeteer flags so arm64 containers
  do not depend on x86 browser downloads.
- Treat missing default runtime artifacts as empty-state only when upstream runtime roots are empty:
  the checkers remain strict once repo ontology source inputs or handoff batches exist, so the
  repair removes false drift without masking real stale-output failures.
- Refresh generated metadata in the same change: the runbook registry, quality tooling inventory,
  and DocOS catalog must stay synchronized with the repaired proof entrypoints or policy closure
  simply moves from runtime drift to documentation drift.

______________________________________________________________________

## Risks / Trade-offs

- Risk: empty-state tolerance could hide a missed generator invocation.
  Mitigation: only allow absence when the corresponding source runtime root is empty and keep
  targeted tests for source-present failure behavior.
- Risk: arm64 bootstrap logic could diverge from other hosted runners.
  Mitigation: keep the bootstrap in shared tracked CI/proof surfaces and regenerate the canonical
  `.gitlab-ci.yml` alongside the template change.
- Risk: root-safe Mermaid browser flags could hide genuine sandbox regressions on developer hosts.
  Mitigation: only auto-inject the Puppeteer no-sandbox config when the render check runs as root,
  which matches the hosted CI container case rather than regular local user sessions.
- Risk: regenerated metadata can drift again on later proof-entrypoint changes.
  Mitigation: keep metadata refresh in the same tracked change and let policy continue enforcing the
  generated surfaces.

______________________________________________________________________

## Migration Plan

- land the active OpenSpec change artifacts on `task/ci-arm64-tooling`
- keep the generated GitLab pipeline and metadata surfaces synchronized with the repaired proof
  entrypoints
- rerun the relevant local proof/tests and wait for hosted `dev` and `master` pipelines to clear
- archive the change after integration and proof-lane closure are complete

______________________________________________________________________

## Open Questions

- None for the current scope; follow-up runner-fleet work, if needed, should land as a separate
  change.
