# Tasks: CLI Framework Cyclopts Self-Check

---

## Status

- State: archived
- Progress: 69/69 completed
- Last Updated: 2026-06-04

## 1. Baseline And Authority

- [x] 1.1 Confirm primary checkout is on `dev`.
- [x] 1.2 Confirm primary checkout is clean before task creation.
- [x] 1.3 Confirm `origin/dev` and `origin/master` CI are green for the previous batch.
- [x] 1.4 Confirm linked integration worktree exists.
- [x] 1.5 Confirm locked kernel-convergence worktree is untouched.
- [x] 1.6 Create task worktree.
- [x] 1.7 Read `AGENTS.md`.
- [x] 1.8 Read `.config/tooling/repo/cli_framework.toml`.
- [x] 1.9 Read `.config/tooling/repo/optional_dependencies.toml`.
- [x] 1.10 Read `openspec/specs/runtime-readiness/spec.md`.

## 2. OpenSpec Modeling

- [x] 2.1 Create OpenSpec change.
- [x] 2.2 Write proposal.
- [x] 2.3 Write design.
- [x] 2.4 Write runtime-readiness spec delta.
- [x] 2.5 Write task checklist.
- [x] 2.6 Validate OpenSpec change strictly.
- [x] 2.7 Run spec-deltas before archive.

## 3. CLI Inventory

- [x] 3.1 Locate `repo.check.cli.framework` registry entry.
- [x] 3.2 Confirm command is callable-bound before this migration.
- [x] 3.3 Inspect existing Cyclopts helper pattern.
- [x] 3.4 Inspect CLI framework runtime owner.
- [x] 3.5 Inspect CLI config self-check expectations.
- [x] 3.6 Inspect help-contract lock location.
- [x] 3.7 Inspect policy loader snapshot tests.
- [x] 3.8 Inspect command registry binding tests.

## 4. Implementation

- [x] 4.1 Convert `framework.py` imports to Cyclopts runtime helpers.
- [x] 4.2 Add Cyclopts app declaration.
- [x] 4.3 Preserve `--root`.
- [x] 4.4 Preserve repeated `--path`.
- [x] 4.5 Add `--config`.
- [x] 4.6 Add `--config-section`.
- [x] 4.7 Add `--log-json`.
- [x] 4.8 Route callback locals through `prepare_cyclopts_callback_args`.
- [x] 4.9 Keep `_run_cli_framework_import_check` as runtime owner.
- [x] 4.10 Bind `main` with `cyclopts_app_main(app)`.
- [x] 4.11 Change command registry kind to `cyclopts_app`.
- [x] 4.12 Add `repo.check.cli.framework` to the pilot command set.
- [x] 4.13 Update policy snapshot tests.
- [x] 4.14 Update command registry tests.
- [x] 4.15 Add Cyclopts entrypoint tests.
- [x] 4.16 Add CLI config self-check coverage for the migrated module.
- [x] 4.17 Regenerate help contract if required.

## 5. Focused Validation

- [x] 5.1 Run focused CLI framework tests.
- [x] 5.2 Run focused CLI config tests.
- [x] 5.3 Run focused command registry tests.
- [x] 5.4 Run `repo check cli framework`.
- [x] 5.5 Run `repo check cli config`.
- [x] 5.6 Run `repo check cli help-contract`.
- [x] 5.7 Run `repo check cli smoke` for the migrated command if path scoping is available.
- [x] 5.8 Run root help for `di-effect repo check cli framework --help`.

## 6. Repository Gates

- [x] 6.1 Normalize module layout after Python file edits.
- [x] 6.2 Run governed-python changed-scope layout check.
- [x] 6.3 Run python-blank-lines changed-scope layout check.
- [x] 6.4 Run module-layout changed-scope check.
- [x] 6.5 Run docs fast for changed Markdown files.
- [x] 6.6 Run OpenSpec strict validation.
- [x] 6.7 Run OpenSpec spec-deltas.
- [x] 6.8 Run skill-scan.
- [x] 6.9 Run skill-proof.
- [x] 6.10 Run skill activation check.
- [x] 6.11 Run fast-cached policy.

## 7. Archive Verification

- [x] 7.1 Update archived tasks to match the OpenSpec-scoped closeout.
- [x] 7.2 Archive OpenSpec change.
- [x] 7.3 Run archive-layout.
- [x] 7.4 Run live-spec-diff.
- [x] 7.5 Re-run spec-deltas.
- [x] 7.6 Re-run focused tests after archive.
- [x] 7.7 Re-run docs fast after archive.
- [x] 7.8 Re-run fast-cached policy after archive.
