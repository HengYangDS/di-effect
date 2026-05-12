# Proposal: Fix Hosted Docs Markdownlint Bootstrap

---

## Why

Hosted GitLab docs jobs failed after repository content checks passed because the clean runner could
not find a global `markdownlint-cli2` executable. Local focused checks passed on developer machines
that already had a suitable executable or cached toolchain, so the missing hosted dependency was not
frontloaded before `dev` and `master` were pushed.

The failure was a command-resolution contract gap, not a markdown content issue. Documentation proof
lanes that depend on Node-backed quality tools need one canonical fallback path that works in clean
hosted containers and in local hosted-job emulation.

---

## What Changes

In scope:

- Resolve markdownlint through the shared npx command-discovery helper instead of assuming a global
  `markdownlint-cli2` executable.
- Prefer a locally available `markdownlint-cli2` when present, and otherwise fall back to the
  tracked `markdownlint-cli2` npx package.
- Tighten the shared npx helper type contract so required command resolution returns a non-optional
  command sequence.
- Initialize hosted docs artifacts before docs checks so a real failure is not obscured by missing
  artifact upload noise.
- Repair copied linked-worktree git metadata in hosted GitLab local emulation and make changed-path
  filters fail closed when git diff resolution fails.
- Align hosted GitLab policy cache initialization with the declared `cli_commands.json` cache path.
- Carry the GitLab local frontloaded governance-facts changed scope into hosted docs-job emulation
  so synthetic git baselines do not expand changed-only docs checks to the whole repository.
- Harden pip/uv bootstrap warnings by creating caches before pip, avoiding deprecated pip warning
  controls, and setting uv link mode explicitly.
- Document the hosted docs-job emulator gate in the CI closeout path and CI drift triage skill.

Out of scope:

- Installing markdownlint globally in CI images.
- Changing markdownlint rules or waiving markdown lint failures.
- Publishing task or integration branches.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=hosted-docs-markdownlint-toolchain; reuse=extend; change=hosted
  docs proof lanes must resolve Node-backed markdown lint tooling through canonical command
  discovery with a tracked npx fallback and local hosted docs emulation before closeout;
  facet:lifecycle=validation,runtime; facet:surface=cli,docs; facet:consumer=agent,human;
  facet:authority=repo-local

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `.config/ci/gitlab-ci.yml.template`
  - `.gitlab-ci.yml`
  - `.config/ci/github-actions.yml.template`
  - `.github/workflows/ci.yml`
  - `.config/ci/README.md`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/markdown/lint_runtime.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/process/commands/discovery.py`
  - `tests/unit/di_effect_tooling/repo/ci/test_gitlab_bootstrap_paths.py`
  - Path:

    ```text
    tests/unit/di_effect_tooling/docs/checks/commands/quality/markdown/linting/test_lint_runtime_command.py
    ```

  - `tests/unit/di_effect_tooling/process/commands/test_discovery.py`
  - `skills/di-effect-ci-emulator-drift-triage/references/hosted_ci_drift_reference.md`

- Interfaces, migrations, or operational risks:

  - Hosted docs jobs now require Node.js/npm availability, which the docs job already bootstraps for
    browser-backed doc checks.
  - Clean hosted runners without a global markdownlint install should execute the tracked npx
    package instead of failing on executable discovery.
