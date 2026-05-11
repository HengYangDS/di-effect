# Proposal: Recover Fast Proof And Bootstrap Contracts

---

## Why

A clean Windows rebuild exposed several regressions in the repository's fast proof path:

- `di-effect test run --fast` forced a repo-local pytest temp path that could grow past practical
  Windows path limits;
- proof and policy repairs that narrowed helper implementations broke compatibility wrappers and
  structured-report expectations relied on by the governed proof surface; and
- shared bootstrap and archive helpers drifted on explicit upstream resolution and Windows-safe
  local path handling.

The repository needs fast proof and local bootstrap contracts to stay executable on a fresh Windows
workstation without weakening policy coverage.

---

## What Changes

In scope:

- Restore Windows-safe direct fast-test temp handling for `di-effect test run`.
- Restore governed proof compatibility surfaces after helper extraction and report-shape cleanup.
- Restore shared bootstrap and archive helper behavior for explicit upstream resolution and
  boundary-safe Windows path handling.
- Refresh generated governance artifacts required by the fast policy lane after the repair.

Out of scope:

- New proof lanes or policy groups.
- Work-tracking authority or MCP readiness policy changes.
- A broad redesign of task closeout, archive workflows, or pytest discovery.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=fast-proof-runtime; reuse=extend; change=direct fast proof
  entrypoints on Windows MUST avoid temp-root path inflation and keep governed proof compatibility
  surfaces executable after internal helper refactors
- `control-plane-coordination`: subject=worktree-bootstrap-archive; reuse=extract; change=task and
  integration bootstrap or archive flows MUST reuse the shared upstream helper for explicit branch
  resolution and keep local archive path handling inside allowed module boundaries

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

---

## Impact

- Affected code/tests:

  - `packages/di-effect-tooling/src/di_effect_tooling/git/commands.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/task_branch/archive.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/quality/optional_dependencies.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/opportunity/cli/skill/sync.py
    ```

  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/catalog`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/strict/cli/audits.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/tests/cli/run.py`
  - `tests/unit/di_effect_tooling/tests/cli/test_run.py`
  - targeted package-owned proof and policy regression tests under `tests/unit/di_effect_tooling/`
  - generated governance artifacts refreshed by `di-effect policy run --mode fast`

- Interfaces, migrations, or operational risks:

  - direct Windows `di-effect test run --fast` now defers default temp-root selection to pytest when
    no explicit `--basetemp` is requested;
  - shared upstream resolution now accepts explicit branch names and always returns one stable
    string result for downstream bootstrap and archive helpers; and
  - local archive helpers no longer rely on a private Windows long-path import outside their
    governed boundary.
