# Tasks: CLI Cyclopts Module Layout Normalizer Leaf Migration

---

## Status

- State: archived
- Progress: 72/72 completed
- Last Updated: 2026-06-03

## 1. Baseline And Authority

- [x] 1.1 Confirm primary checkout is on `dev` and clean.
- [x] 1.2 Confirm the task worktree is on
  `task/cli-cyclopts-module-layout-normalizer-leaf-migration`.
- [x] 1.3 Confirm the locked kernel-convergence worktree is not modified or removed.
- [x] 1.4 Read `AGENTS.md` for task-worktree and command-plane constraints.
- [x] 1.5 Read the active command-plane directive.
- [x] 1.6 Read the CLI framework authority.
- [x] 1.7 Read the current kernel CLI pilot specification.
- [x] 1.8 Read the existing module-layout checker Cyclopts implementation.
- [x] 1.9 Read the current module-layout normalizer Typer implementation.
- [x] 1.10 Read existing normalizer safety tests.

## 2. Change Modeling

- [x] 2.1 Create the OpenSpec change.
- [x] 2.2 Write proposal scope and exclusions.
- [x] 2.3 Write design behavior preservation notes.
- [x] 2.4 Add a kernel spec delta for the normalizer Cyclopts pilot.
- [x] 2.5 Record this 91-step task checklist as the batch closure predicate.
- [x] 2.6 Validate the proposed OpenSpec change before implementation.

## 3. CLI Inventory

- [x] 3.1 Locate the `repo.normalize.module-layout` registry entry.
- [x] 3.2 Locate the tracked help contract entry.
- [x] 3.3 Locate CLI framework pilot tests.
- [x] 3.4 Locate command-plane Cyclopts pilot registry tests.
- [x] 3.5 Locate CLI framework policy tests.
- [x] 3.6 Confirm skill contracts reference the normalizer command shape.
- [x] 3.7 Confirm no command guidance requires direct module invocation.

## 4. Implementation

- [x] 4.1 Replace Typer imports with Cyclopts pilot runtime imports.
- [x] 4.2 Add `typing.Annotated` option metadata.
- [x] 4.3 Build the public command text from the command-plane registry.
- [x] 4.4 Convert the Typer app to `cyclopts.App`.
- [x] 4.5 Preserve positional path parsing with `cyclopts.Parameter(name="*")`.
- [x] 4.6 Preserve `--apply` as a positive-only boolean.
- [x] 4.7 Preserve `--changed-only` as a positive-only boolean.
- [x] 4.8 Preserve `--all` mapped to the existing `all_files` runtime field.
- [x] 4.9 Preserve `--base` and `--head` changed-scope refs.
- [x] 4.10 Preserve `--rebuild` as a positive-only boolean.
- [x] 4.11 Preserve `--allow-large-migration` as a positive-only boolean.
- [x] 4.12 Preserve `--config`, `--config-section`, and `--log-json` command-plane plumbing.
- [x] 4.13 Add a public `run(args)` runtime API.
- [x] 4.14 Keep `_run_normalize_module_layout` as the runtime owner.
- [x] 4.15 Replace Typer output calls with framework-neutral output helpers.
- [x] 4.16 Bind `main = cyclopts_app_main(app)`.

## 5. Registry And Authority

- [x] 5.1 Add `repo.normalize.module-layout` to the Cyclopts pilot command ids.
- [x] 5.2 Mark the registry entry as `cyclopts_app`.
- [x] 5.3 Update command-plane Cyclopts pilot expectations.
- [x] 5.4 Update CLI framework policy expectations.
- [x] 5.5 Update framework interface tests if expected pilot counts or fixtures drift.
- [x] 5.6 Regenerate the help contract if Cyclopts help text intentionally differs.

## 6. Focused Tests

- [x] 6.1 Add a Cyclopts entrypoint test for positional paths.
- [x] 6.2 Add a Cyclopts entrypoint test for `--apply --changed-only`.
- [x] 6.3 Add a Cyclopts entrypoint test for `--all --allow-large-migration`.
- [x] 6.4 Add a Cyclopts entrypoint test for `--base` and `--head`.
- [x] 6.5 Add a Cyclopts entrypoint test for `--rebuild`.
- [x] 6.6 Add a Cyclopts entrypoint test for config and JSON log plumbing.
- [x] 6.7 Preserve existing full-apply drift guard tests.
- [x] 6.8 Add or preserve direct `run(args)` runtime API coverage.
- [x] 6.9 Run focused normalizer CLI tests.
- [x] 6.10 Run focused CLI framework and command-plane registry tests.

## 7. Behavior Checks

- [x] 7.1 Run `di-effect repo normalize module-layout --apply --changed-only`.
- [x] 7.2 Run an explicit-path normalizer command without applying changes.
- [x] 7.3 Run the CLI framework check.
- [x] 7.4 Run the CLI help-contract check.
- [x] 7.5 Run the CLI smoke check.
- [x] 7.6 Confirm changed skill contracts still point at canonical `di-effect` commands.

## 8. Repository Gates

- [x] 8.1 Run changed-only module-layout normalization after edits.
- [x] 8.2 Run governed-python layout check.
- [x] 8.3 Run python blank-line layout check.
- [x] 8.4 Run module-layout check without cache.
- [x] 8.5 Run docs fast for changed Markdown files.
- [x] 8.6 Run OpenSpec official validation.
- [x] 8.7 Run OpenSpec spec-deltas check.
- [x] 8.8 Run skill-scan check.
- [x] 8.9 Run skill-proof check with findings as failures.
- [x] 8.10 Run skill activation working-tree check.
- [x] 8.11 Run fast-cached policy on the task worktree.

## 9. Repo Closeout Protocol

Archive, commit, primary closeout, `dev`/`master` push, and remote CI observation are executed by
the repository closeout protocol after this completed OpenSpec checklist. They are not modeled as
OpenSpec change tasks because the official archive operation requires the change-local checklist to
be complete before the archive step runs.
