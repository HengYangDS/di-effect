# Proposal: Stabilize Markdown Frontmatter And GitLab Compat

- **ID**: `stabilize-markdown-frontmatter-and-gitlab-compat`
- **Status**: active
- **Created**: 2026-04-17

## Why

The repo markdown formatter let `mdformat` parse raw YAML frontmatter directly. When that parser
rewrote the file, a valid leading metadata block could be transformed into ordinary body headings
before repo post-processing ran, which corrupted governed documents without any user error.

GitLab hosted compatibility lanes also had a deterministic long-tail on Linux arm64 runners.
Python 3.7 and 3.8 cold installs resolved `duckdb` to a source build, which added roughly
half-hour variance to otherwise healthy pipelines and made hosted CI recovery depend on cache
warmup instead of a stable bootstrap contract.

---

## What Changes

In scope:

- protect and restore one valid leading YAML frontmatter block before and after `mdformat` runs
- add regression coverage for frontmatter preservation and GitLab compat bootstrap behavior
- apply a tracked GitLab arm64 Python 3.7/3.8 constraint overlay during hosted CI bootstrap
- sync the generated GitLab CI file from the template

Out of scope:

- changing the supported Python compatibility matrix
- changing published package dependency ranges for all `duckdb` consumers
- replacing `mdformat` or redesigning the hosted CI topology

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: subject=markdown-frontmatter-preservation; reuse=extend; change=Repo markdown formatting helpers must preserve one valid leading YAML frontmatter block while continuing ordinary body formatting.
- `proof-lane-execution`: subject=gitlab-arm64-legacy-compat-bootstrap; reuse=extend; change=GitLab compatibility lane bootstrap must apply the tracked duckdb constraint on arm64 Python 3.7 and 3.8 runners so cold installs stay wheel-backed and time-bounded.

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/docs/mdformat.py`
  - `tests/unit/scripts/test_run_markdown_format.py`
  - `.config/ci/gitlab-ci.yml.template`
  - `.gitlab-ci.yml`
  - `.config/requirements/requirements-gitlab-python-compat-aarch64.txt`
  - `tests/unit/scripts/test_check_ci_template_consistency.py`

- Interfaces, migrations, or operational risks:

  - GitLab arm64 Python 3.7/3.8 lanes now pin `duckdb` to a known wheel-backed release
  - local formatting behavior changes only for files with a valid leading YAML frontmatter block
