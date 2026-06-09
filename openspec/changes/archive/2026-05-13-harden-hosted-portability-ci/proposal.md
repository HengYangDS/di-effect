# Proposal: Harden Hosted Portability CI

---

## Why

Hosted GitLab CI now reaches the Python portability matrix after the architecture lane passes, and
every matrix lane fails for environment drift rather than product behavior. The failures show that
the portability proof lane mixes package compatibility tests with host-only dev-tooling assumptions,
pure command-planning tests require Node/npx, and runtime-floor/py38 startup imports can fail before the real
test surface runs.

This needs to be fixed as one mechanism because one-off patches would keep remote CI in a
fail-one-lane-at-a-time loop.

---

## What Changes

In scope:

- Make hosted Python portability lanes bootstrap only version-compatible tooling and keep
  `di-effect repo check runtime dev-toolchain` aligned with the active interpreter.
- Prebind policy module attributes through the shared lazy-policy helper so import-time consumers do
  not depend on module-level fallback behavior.
- Harden runtime-floor compatibility runtime startup for `attrs` and persistent map backends.
- Make command construction and planning tests independent of unavailable Node/npx executables.
- Harden Typer context annotations and repository scans exposed by hosted Python matrix tests.
- Record warning classification and closeout proof guidance in the CI drift skill reference.
- Harden local hook branch cleanup so Git worktree status markers are parsed before branch deletion
  candidates are evaluated.
- Make DocOS registry materialization clock-stable so hosted policy jobs do not fail solely because
  the wall-clock date changed after local closeout.
- Seed hosted and local GitLab pip/uv cache directories during bootstrap so empty cache paths do not
  produce repo-owned warning noise.
- Keep optional-service import tests anchored on repo-owned lazy import boundaries so all Python
  matrix lanes can prove missing optional dependencies without depending on module-level
  implementation details.
- Keep hosted full-test lanes from treating repository-wide coverage fail-under as a test-stage
  failure while preserving coverage artifacts for diagnosis.
- Run pydantic optional lockfiles in isolated smoke environments with `pip check` and runtime major
  version proof, so optional resolver drift cannot corrupt the shared command-plane interpreter.

Out of scope:

- Changing branch publication rules for `task/*` or `integration/*`.
- Removing the hosted Python portability matrix.
- Adding a new compatibility boundary beyond the existing runtime floor contract.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-python-portability-proof-lane; reuse=extend; change=hosted
  portability lanes must front-load version-compatible bootstrap, avoid host-only planning
  dependencies, and seed repo-local cache paths before GitLab cache upload;
  facet:lifecycle=validation,runtime; facet:surface=cli; facet:execution=container;
  facet:consumer=agent,human; facet:authority=repo-local
- `runtime-readiness`: subject=dev-toolchain-readiness-profile; reuse=extend; change=dev-toolchain
  readiness checks must evaluate only tools applicable to the active pre-floor Python through 3.10+
  interpreter; facet:lifecycle=runtime,validation; facet:surface=cli; facet:consumer=agent,human;
  facet:authority=repo-local
- `document-lifecycle`: subject=docos-registry-materialization; reuse=extend; change=DocOS registry
  generated outputs must remain deterministic across wall-clock-only changes and update freshness
  dates only when registry content changes; facet:lifecycle=validation,runtime; facet:surface=cli;
  facet:consumer=agent,human; facet:authority=repo-local
- `proof-lane-execution`: subject=hosted-test-stage-proof-lane; reuse=extend; change=hosted full
  tests must separate test success, coverage artifact generation, coverage threshold enforcement,
  and optional dependency compatibility into owned lanes; facet:lifecycle=validation,runtime;
  facet:surface=cli; facet:execution=container; facet:consumer=agent,human;
  facet:authority=repo-local

---

## Impact

- Affected code/tests:

  - `.gitlab-ci.yml`
  - `.config/ci/gitlab-ci.yml.template`
  - `.config/ci/gitlab-ci.local.yml`
  - `.config/ci/gitlab-ci.local.matrix.yml`
  - `.config/ci/github-actions.yml.template`
  - `.config/ci/run_optional_pydantic_smoke.sh`
  - `.github/workflows/ci.yml`
  - `.config/ci/README.md`
  - `pyproject.toml`
  - `.config/requirements/requirements-dev.txt`
  - `packages/removed runtime package/src/removed_runtime_namespace/runtime/attrs.py`
  - `packages/removed runtime package/src/removed_runtime_namespace/runtime/maps/backend.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/checks/cli/dev_toolchain.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/runtime/policy/loading.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/process/commands/discovery.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/markdown/lint_runtime.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/mermaid/command_signatures.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/workspace/branch_cleanup.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/docos/registry/materialize.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/docos/registry/render.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/tools/data_map/service/app.py`
  - `tests/`
  - `skills/di-effect-ci-emulator-drift-triage/references/hosted_ci_drift_reference.md`

- Interfaces, migrations, or operational risks:

  - Hosted GitLab pipelines for `dev` and `master` should stop failing on portability bootstrap
    drift or test-stage gate conflation and expose real package/test regressions earlier.
  - Local closeout must include GitLab local and GitHub act proof so warning classification is
    captured before another remote push.
