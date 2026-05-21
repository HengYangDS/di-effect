# Design: ci-gate-strict-push-convergence

---

## Approach

This change treats the failing gates as evidence, not noise. The repair preserves the existing
branch policy and makes the failing proof surfaces true again.

- Skills-system IO now follows one SSOT boundary: TOML files use
  `di_effect_stdlib.config.loaders.formats.toml`, plain text uses `di_effect_stdlib.io.text`, and
  line-oriented reads use `read_lines` or `read_text_lines`.
- Test TOML fixtures use `tests._toml.write_toml_text_file` so tests express TOML intent without
  open-coded path writes.
- The Docker gate image installs the tools already required by `.pre-commit-config.yaml`, and the
  gate healthcheck verifies those tools are present before a CI run is considered ready.
- The root wrapper still fails closed for host system Python, but accepts the explicitly declared
  container Python when `DI_EFFECT_IN_DOCKER_GATE=1`.
- The autonomy container bootstrap projects linked-worktree Git metadata through process environment
  only. When `/workspace/.git` points at a host gitdir that is unavailable inside the container, the
  bootstrap maps the host worktree parent through the mounted `/host-worktrees` mirror, so Git can
  resolve the `.git` file without rewriting it or leaking `GIT_DIR` into nested test repositories.
- Full policy keeps handoff recovery fail-closed only when handoff batches exist. A clean Docker
  runner with no `var/reports/handoffs` batches treats a missing runtime-only recovery contract as
  empty state instead of requiring a pre-existing `var/artifacts` file.
- Local Docker gate and hosted CI templates set a bounded `DI_EFFECT_TEST_WORKERS` value so full
  tests replace `-n auto` with an explicit worker count instead of oversubscribing constrained CI
  containers.
- Local full CI invokes the same no-fail coverage posture as hosted CI test jobs: coverage XML/HTML
  artifacts remain produced, while repository-wide coverage fail-under stays owned by a dedicated
  coverage lane rather than the general test stage.
- Repo Python subprocess-env scanning uses cheap execution/repo-module text signals before AST
  analysis, preserving the canonical rule while avoiding unrelated all-repo AST work in xdist.

## Alternatives

- Keeping `push=skip` was rejected because it makes remote synchronization succeed without proving
  the repository.
- Allowlisting the text-boundary violations was rejected because all affected call sites can use
  existing canonical helpers without behavior changes.
- Relying on host-installed `taplo` or `shfmt` was rejected because the CI gate contract is
  Docker-owned.
- Rewriting linked-worktree `.git` files inside the mounted workspace or exporting global `GIT_DIR`
  was rejected because host Git metadata remains the SSOT and tests create nested Git repositories.
- Generating `var/artifacts/handoffs/recovery_contract.json` before every CI run was rejected
  because the checker can distinguish empty state from missing evidence.
- Leaving xdist at host-reported CPU auto-scaling was rejected because container CPU visibility can
  overstate practical worker capacity and cause worker crashes before test summaries are emitted.
- Enforcing repository-wide coverage fail-under inside `di-effect ci pipeline --mode full` was
  rejected because hosted GitHub/GitLab jobs already collect coverage with `--no-cov-fail`; the
  local CI-equivalent gate should match that contract instead of creating a stricter, divergent
  lane.
