# Tasks: Derive The Repository From Its Product

Each task gives one action and the condition that closes it. The execution history this file has carried
remains in its earlier revisions in Git; only what a later task needs stays here, and pruning it changed
no task's identity, order or completion state.

## 0. Change Preparation

- [x] 0.1 Bind exact lane, native scope, protected resources, and preserved preimages.
- [x] 0.2 Resolve the kernel owner, official artifact instructions, and implementation boundaries.
- [x] 0.3 Re-derive the target from the product and the bound ETHOS base, and obtain the owner's approval of it.
      Approved 2026-11-14; the retained analysis names a verdict for each of 72 parts.
- [x] 0.4 Select the official `spec-driven` schema, remove the repository's own schema and capability metadata,
      and remove the 22 governance capability files whose every requirement this Change removes.
      Done when strict validation of every Change and specification passes.

## 1. Runtime Repairs Completed Before The Re-scope

- [x] 1.4 Converge changed-scope materialization without weakening path or custody admission.
- [x] 1.5 Converge MCP request/runtime boundaries with actual CLI-backed consumers.
- [x] 1.6 Converge autonomy execution and replace unconditional integration readiness natively.
- [x] 1.8 Dispose shared resource identities once per cleanup attempt across all lifetimes;
      qualify failure/recovery. Evidence: `current-native-full-source-20261107/post-retirement-current-qualification/`.
- [x] 1.9 Preserve bounded async task ownership and repeated Future positions; await cancellation
      cleanup and qualify parent/child cancellation and core consumers. Evidence: `async-gather-custody-20261109/`.
- [x] 1.10 Correct KS drift measurement at complete empirical-CDF jumps; accept identical/tied,
      resampled, asymmetric and disjoint distributions through public quality checks.
      Evidence: `async-gather-custody-20261109/ks-domain/`.

## 2. Qualification Completed Before The Re-scope

- [x] 2.4 Qualify ADR-001 custody/GC/recovery, real consumers/matrix, deterministic plans and ADR-029 backends.
- [x] 2.7 Reconcile the cleanup evidence loss, retain incident and recovery findings, and requalify
      current-source consumers without representing replay as original custody.
      Evidence: `build/evidence/quality/cleanup-scope-incident-20261113/` and
      `build/evidence/quality/whole-source-suite-20261114/rerun-c49222275/qualification.json`.

## 3. Product Independence

- [x] 3.1 Make the test harness run without the tooling: the root and `tests/` conftest files, the path
      bootstrap and the reporting helpers.
      Done when no harness file outside the tooling's own test tree imports `di_effect_tooling` and the product
      test directories pass.
- [x] 3.2 Move the event contract from `di-effect-contracts` to `di-effect-adapters` and repoint its importers;
      orchestration declares its dependency on adapters.
      Done when `di_effect_contracts.events` has no importer and the messaging and orchestration tests pass.
- [x] 3.3 Move the example catalog and its document reader from the tooling to `examples/`.
      Done when the example tests pass and import nothing from the tooling.
- [x] 3.4 Build the product CLI (`init`, `doctor`, `resources`) on Cyclopts with its own options, rendering
      and error mapping; `doctor format` and the per-command configuration layer leave the product CLI, and
      `orchestration task invoke` is mounted as a plugin of `di-effect-orchestration`.
      Done when no kept CLI module imports `di_effect_tooling`, Typer or Click and the CLI tests pass.
- [x] 3.5 Move the resource-pack implementation and its tests from the tooling into `di-effect-cli`, free of
      tooling imports.
      Done when every `di-effect resources` command and its tests pass from the CLI package alone.

## 4. Retirement Of The Control Plane

- [x] 4.1 Delete `di-effect-tooling`, the CLI's `control_plane` and `command_plane`, their tests and helpers,
      and the tooling's configuration under `.config/tooling`.
      Done when no tracked source or test names a deleted module and the product tests pass.
- [x] 4.2 Delete the providers that the deletion leaves without a consumer: `di-effect-contracts`, the
      governance `kernel` and `epoch`, the three runtime-plan bridges, the Temporal maintenance workers in
      `di-effect-orchestration` that only the tooling's autonomy runtime imports, and the three packages that
      nothing imports (`surface`, `ai`, `security`), with their tests and manifest rows.
      Done when nine distributions remain under `packages/` and the product tests pass.
- [x] 4.3 State the layering of the kept packages, and the ban on importing a removed tree, as import-linter
      contracts under `.config/checks/import-linter/`; no kept manifest declares a removed distribution.
      Done when `lint-imports` passes on the kept packages with those contracts.

## 5. Native Proof Path

- [x] 5.1 Make the root a uv workspace over every package with one root `uv.lock` and its dependency
      groups; every package reads its version from `VERSION`; the lock declares the exclusive extras in conflict.
      Done when `uv sync --locked` followed by the product tests and `di-effect doctor --help` passes on
      Python 3.12, 3.13 and 3.14.
- [x] 5.2 Declare the toolchain in `.config/mise/` with its lock and the verbs `bootstrap`, `check` and `fix`;
      move every Pixi task and justfile recipe to a mise task or a Nox session, or drop it, as the design lists.
      Done when `ethos status` reports no toolchain gap and the three verbs run from a fresh checkout.
- [x] 5.3 Add `noxfile.py` with the sessions the product needs: tests per interpreter, dependency audit and
      type check.
      Done when each session passes locally and writes the reports its gate declares.
- [x] 5.4 Give each native tool one carrier under `.config/checks/` and remove the tool tables from
      `pyproject.toml`; coverage keeps one floor of 95 over the kept sources.
      Done when `mise run check` passes and `ethos status` reports no embedded-policy or configuration gap.
- [x] 5.5 Describe both Forge pipelines in one CUE model under `.config/ci/` and generate their files with
      `ethos lane project`.
      Done when `ethos lane project --check` passes and no pipeline step is inline shell.
      Note: the ten retired scripts under `.config/ci/scripts/` left on 2026-11-21, under ETHOS 0.2.0-beta.11
      which admits a deletion under that prefix.
- [x] 5.6 Bind the proof to ETHOS providers and to verified Nox sessions.
      Done when `ethos prove --full --execute` passes and no gate runs a `di-effect` command.
      Done 2026-11-28 at `6726a0f6a`: the whole proof passed and no gate ran a `di-effect` command;
      `behavior` ran the first declared interpreter and `python-matrix` the two others, as the design's
      ruling of 2026-11-22 sets.
- [x] 5.7 Delete Pixi, tox, the justfile, the pre-commit suites, the requirement locks and the hand-written
      pipeline templates and scripts.
      Done when no tracked file instructs a command of a deleted tool and tasks 5.1 to 5.6 still pass.
- [x] 5.8 Make the service stacks under `tools/` start from their own images and plain Compose services,
      without repository commands or the tooling's Dockerfile, and add the integration session that runs
      against them.
      Done when each kept stack starts and its integration session passes; a stack no kept code uses is removed.
      Kept and proved by the `services` session: `integration` and `lineage`, the quant daily example
      included. The orchestrator stacks are not rebuilt here: DR-0050 gives each a stack only with a
      proof that runs an exported pipeline, in the Change that carries it out.
      Note: commit `f5eb2f4a6` passed the worktree admission per path and was staged with Git, under an
      index-admission defect of 0.2.0-beta.10 that its release lead confirmed; not used since beta.11.

## 6. Records

- [x] 6.1 Remove `rules/`, `system/` except the runtime declaration `system/surfaces.toml`, the generated
      registries, the skills, and the profile's references to them.
      Done when the ETHOS `openspec` and `docs-registry` gates pass.
      Note: `ethos status` reports no gap since `7b47020a8`. The condition named `skills` until
      2026-11-16; no proof set runs that gate and a repository without skills cannot meet it.
- [x] 6.2 Retire the documents that describe deleted machinery, give the kept documents their front matter and
      README entrances, and put the decision records in the ETHOS record form. One record supersedes the
      eight records whose subject is removed (0038, 0039, 0042, 0043, 0045 to 0048); 0040, 0041 and 0044
      keep their product ruling.
      Done when `ethos status` reports no document or decision gap.
      Done 2026-11-16. The 159 differences between ruling and code that the records name are decided in
      draft Changes, not here.
- [x] 6.3 Prune the kept modules that only deleted code imported and exercise every kept source file.
      Done when the behaviour provider reports no unexercised product file and coverage is at least 95.

## 7. Qualification

- [x] 7.1 Hold the whole supply at its latest stable release in `uv.lock`, the mise lock, the images and the
      pinned Actions on Python 3.12-3.14.
      Done when `uv lock --upgrade --dry-run` on the release commit names no package update; every
      package that `uv tree --outdated --universal --frozen` lists is held by a named cap; every
      image and tool names its latest stable release by tag and digest, and every Action by commit
      with its release, or the release notes give the reason; and the service tests pass on the
      images. ETHOS is pinned by its own binding, outside this task.
      Refreshed on 2026-12-01 for the release, on the owner's answer of that day: eleven packages in
      the lock, the `ty` pin of the check group, and six images; `dbt-core`'s pre-releases refused.
      Every service test passed on the new images (18 tests). Three deviations are carried in the
      release notes: the caps of dbt 1.x, Prefect, Dagster and `botocore` hold twelve packages below
      their newest releases; the DolphinDB image's patch is published for amd64 only; and the
      pipeline that ETHOS 0.2.0-beta.12 projects pins `jdx/mise-action` v5.2.7, not v5.4.0.
      Done 2026-12-01 on the tree of `a0aa2695e`, the commit tagged `v0.5.0` (its `uv.lock` and
      `pyproject.toml` are those the checks read that afternoon): the upgrade dry run names no package
      update; the exact pins of the check group and the build constraints (`hatchling` 1.33.0,
      `editables` 0.6) are at their newest release; Python 3.12.16, 3.13.18 and 3.14.10 are the newest
      patches; `actions/checkout` and `actions/upload-artifact` are pinned at the commits of their
      newest releases, v7.0.1 and v7.0.2. The tagged release notes name v5.3.0 as the newest
      `mise-action`; v5.4.0 had been published on 2026-11-28, and `dev`'s copy of the notes says so.
- [x] 7.2 Close the ETHOS governance audit: no gap, no code file above 500 effective lines, coverage of 95; a
      deviation exists only as a recorded, dated row.
      Done when `ethos status` passes and `ethos prove --full --execute` passes at one signed commit.
      Done 2026-11-28 at `6726a0f6a`: `ethos status` passed and so did the whole proof of 5.6.
- [x] 7.3 Prepare the breaking release: `VERSION` 0.5.0, a changelog entry that lists every removed distribution
      and command group, and the release branch role `main` in tracked content.
      Done when the ETHOS release-policy audit passes and the built wheels are the nine kept distributions.
      Prepared on 2026-12-01: `VERSION` 0.5.0, from which the build derives each floor between the
      packages; the section `0.5.0` under a new unreleased section; the page `release-notes-v0.5.0.md`
      and the two lists that link it. The changelog names the six removed distributions and 88 command
      groups. The nine wheels built from that tree are at 0.5.0 with every floor between them at
      0.5.0, and install, import and run `di-effect` in clean environments on Python 3.12 to 3.14.
      Done 2026-12-01: ETHOS's release of the accepted head `a0aa2695e` passed its release-policy audit
      and created the signed tag `v0.5.0`, which is published. On the owner's answer of that day the
      forge holds the release `di-effect v0.5.0 - Narrowed to the product`, created from the tag: its
      description is the notes page, with `mise-action`'s newest release corrected to v5.4.0, and it
      links the nine wheels and nine source distributions rebuilt from the tag, which install, import
      and run `di-effect` in clean environments on Python 3.12 to 3.14. A `github` peer is outside
      this task; the owner decides whether the repository is published there.
- [x] 7.4 Keep this lane's own range out of what is published and landed.
      Done when the probe of the proposal ref that carries the commit to be landed names no commit gap.
      The probe: `ethos publish --ref refs/heads/proposal/<name> --probe-remote`.
      Done 2026-11-28 at `6726a0f6a`: the probe of `proposal/20261121-land-product-tree` named no commit gap.
- [x] 7.5 Give the branch roles their default names on the checkout and on the forge: release `main`,
      candidate `candidate/dev`, Work Lanes under `work/`, proposals under `proposal/`.
      Done when the forge's default branch is `main` and no ref named `master` or `integration/dev`, or
      under `task/` or `submit/`, remains on the checkout or on the forge.
      As read here, the owner's answer of 2026-11-18 covers the steps after the landing: push `main`, move
      the default branch, retire the legacy refs on the forge; a deletion by hand of a ref on the forge is
      not covered. Done 2026-11-28: the forge's default branch is `main`; on the owner's answer of 2026-11-28 the
      forge's `master` and `submit/remote-recovery-20260714` were deleted, both tips ancestors of
      `6726a0f6a`; no ref of those names remains on the checkout or on the forge.
