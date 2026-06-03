# Tasks: CLI Cyclopts CLI Proof Leaf Migration

---

## Status

- State: archived
- Progress: 275/275 completed
- Last Updated: 2026-06-03

## 1. Baseline And Authority

- [x] 1.1 Confirm primary checkout is on `dev`.
- [x] 1.2 Confirm primary checkout is clean before task creation.
- [x] 1.3 Confirm `origin/dev` and `origin/master` are aligned to the latest closed batch.
- [x] 1.4 Confirm linked integration worktree exists.
- [x] 1.5 Confirm locked kernel-convergence worktree is not modified.
- [x] 1.6 Create the task worktree from primary `dev`.
- [x] 1.7 Confirm task worktree branch name.
- [x] 1.8 Confirm task worktree starts clean.
- [x] 1.9 Read `AGENTS.md`.
- [x] 1.10 Read `rules/agents/agents.md`.
- [x] 1.11 Read `rules/agents/directives/active.md`.
- [x] 1.12 Read command-plane directive JSON summary through the active directive.
- [x] 1.13 Read `.config/tooling/repo/cli_framework.toml`.
- [x] 1.14 Read `openspec/specs/kernel/spec.md`.
- [x] 1.15 Read the current help-contract CLI module.
- [x] 1.16 Read the current smoke CLI module.
- [x] 1.17 Read the current completions CLI module.
- [x] 1.18 Read the current CLI framework tests.
- [x] 1.19 Read command-plane Cyclopts pilot registry tests.
- [x] 1.20 Read current help-contract focused tests.

## 2. OpenSpec Modeling

- [x] 2.1 Create the OpenSpec change folder.
- [x] 2.2 Write proposal motivation.
- [x] 2.3 Write proposal scope.
- [x] 2.4 Write proposal exclusions.
- [x] 2.5 Write changed capability summary.
- [x] 2.6 Write impact surface list.
- [x] 2.7 Write design decision summary.
- [x] 2.8 Write help-contract behavior preservation notes.
- [x] 2.9 Write smoke behavior preservation notes.
- [x] 2.10 Write completions behavior preservation notes.
- [x] 2.11 Write registry proof shape.
- [x] 2.12 Write authority proof shape.
- [x] 2.13 Write entrypoint proof shape.
- [x] 2.14 Write command proof shape.
- [x] 2.15 Write risk controls.
- [x] 2.16 Add kernel spec delta.
- [x] 2.17 Include all three CLI proof tool ids in the delta.
- [x] 2.18 Capture help-contract option parity in the delta.
- [x] 2.19 Capture smoke option parity in the delta.
- [x] 2.20 Capture completions option parity in the delta.
- [x] 2.21 Record this 275-step checklist as the batch closure predicate.
- [x] 2.22 Run OpenSpec strict validation before implementation.
- [x] 2.23 Run spec-deltas before implementation.
- [x] 2.24 Normalize OpenSpec Markdown when docs fast reports normalization drift.
- [x] 2.25 Re-run docs fast for the active OpenSpec files after normalization.

## 3. CLI Inventory

- [x] 3.1 Locate the `repo.check.cli.help-contract` registry entry.
- [x] 3.2 Locate the `repo.check.cli.smoke` registry entry.
- [x] 3.3 Locate the `repo.check.cli.completions` registry entry.
- [x] 3.4 Confirm help-contract is not yet declared as Cyclopts.
- [x] 3.5 Confirm smoke is not yet declared as Cyclopts.
- [x] 3.6 Confirm completions is not yet declared as Cyclopts.
- [x] 3.7 Locate help-contract help-lock entry.
- [x] 3.8 Locate smoke help-lock entry.
- [x] 3.9 Locate completions help-lock entry.
- [x] 3.10 Inspect help-contract command options.
- [x] 3.11 Inspect smoke command options.
- [x] 3.12 Inspect completions command options.
- [x] 3.13 Inspect help-contract runtime owner.
- [x] 3.14 Inspect smoke runtime owner.
- [x] 3.15 Inspect completions runtime owner.
- [x] 3.16 Inspect existing command-plane Cyclopts pilot assertions.
- [x] 3.17 Inspect CLI framework pilot authority expected tuple tests.
- [x] 3.18 Inspect CLI framework checker stale-entry behavior.
- [x] 3.19 Confirm no public docs require direct module invocation for these commands.
- [x] 3.20 Confirm skill contracts use canonical `di-effect` command-plane forms.

## 4. Shared Cyclopts Binding Pattern

- [x] 4.1 Select the established `cyclopts.App` pattern.
- [x] 4.2 Select `build_command_plane_tool_text(...)` for command names.
- [x] 4.3 Select `prepare_cyclopts_callback_args(...)` for config plumbing.
- [x] 4.4 Preserve `main = cyclopts_app_main(app)` for each module.
- [x] 4.5 Preserve `negative=False` for positive-only boolean flags.
- [x] 4.6 Preserve explicit negative aliases where the Typer command had them.
- [x] 4.7 Preserve positional arguments with `cyclopts.Parameter(name="*")`.
- [x] 4.8 Preserve repeated option semantics for `--shell`.
- [x] 4.9 Preserve config option names and help text.
- [x] 4.10 Preserve JSON log option name and help text.
- [x] 4.11 Preserve cache option names.
- [x] 4.12 Preserve cache negative option names.
- [x] 4.13 Preserve cache-path option names.
- [x] 4.14 Avoid adding wrapper modules.
- [x] 4.15 Avoid changing runtime owner logic.

## 5. Help-Contract Implementation

- [x] 5.1 Replace Typer imports in help-contract.
- [x] 5.2 Add Cyclopts runtime imports in help-contract.
- [x] 5.3 Add `typing.Annotated` to help-contract.
- [x] 5.4 Build help-contract public command text from the registry.
- [x] 5.5 Convert help-contract app to `cyclopts.App`.
- [x] 5.6 Convert help-contract callback to `@app.default`.
- [x] 5.7 Preserve `--write`.
- [x] 5.8 Preserve `--lock-path`.
- [x] 5.9 Preserve `--jobs`.
- [x] 5.10 Preserve `--timeout`.
- [x] 5.11 Preserve `--config`.
- [x] 5.12 Preserve `--config-section`.
- [x] 5.13 Preserve `--log-json`.
- [x] 5.14 Add explicit-options map for help-contract.
- [x] 5.15 Add or preserve public `run(args)` runtime API.
- [x] 5.16 Keep `_run_help_contract_check` as runtime owner.
- [x] 5.17 Ensure timeout default remains `DEFAULT_TIMEOUT_SECONDS`.
- [x] 5.18 Ensure lock-path default remains `DEFAULT_LOCK_PATH`.
- [x] 5.19 Ensure help contract writing remains unchanged.
- [x] 5.20 Bind help-contract `main` with `cyclopts_app_main(app)`.

## 6. Smoke Implementation

- [x] 6.1 Replace Typer imports in smoke.
- [x] 6.2 Add Cyclopts runtime imports in smoke.
- [x] 6.3 Add `typing.Annotated` to smoke.
- [x] 6.4 Build smoke public command text from the registry.
- [x] 6.5 Convert smoke app to `cyclopts.App`.
- [x] 6.6 Convert smoke callback to `@app.default`.
- [x] 6.7 Preserve positional paths.
- [x] 6.8 Preserve `--verbose`.
- [x] 6.9 Preserve `--jobs`.
- [x] 6.10 Preserve `--timeout`.
- [x] 6.11 Preserve `--version`.
- [x] 6.12 Preserve `--no-version`.
- [x] 6.13 Preserve `--cache`.
- [x] 6.14 Preserve `--no-cache`.
- [x] 6.15 Preserve `--cache-path`.
- [x] 6.16 Preserve `--config`.
- [x] 6.17 Preserve `--config-section`.
- [x] 6.18 Preserve `--log-json`.
- [x] 6.19 Add explicit-options map for smoke.
- [x] 6.20 Add or preserve public `run(args)` runtime API.

## 7. Smoke Runtime Preservation

- [x] 7.1 Keep `_run_cli_smoke_check` as runtime owner.
- [x] 7.2 Preserve repo-root resolution.
- [x] 7.3 Preserve `apply_pythonpath`.
- [x] 7.4 Preserve timeout resolution.
- [x] 7.5 Preserve version resolution.
- [x] 7.6 Preserve cache-enabled resolution.
- [x] 7.7 Preserve cache-path resolution.
- [x] 7.8 Preserve cache loading.
- [x] 7.9 Preserve inventory build.
- [x] 7.10 Preserve path-scoped inventory filtering.
- [x] 7.11 Preserve empty inventory skip behavior.
- [x] 7.12 Preserve parallel job resolution.
- [x] 7.13 Preserve check execution.
- [x] 7.14 Preserve verbose log emission.
- [x] 7.15 Preserve result reporting.
- [x] 7.16 Preserve cache update.
- [x] 7.17 Preserve path tuple after config defaults when explicit paths are present.
- [x] 7.18 Preserve direct runtime namespace compatibility.
- [x] 7.19 Preserve smoke check title output.
- [x] 7.20 Bind smoke `main` with `cyclopts_app_main(app)`.

## 8. Completions Implementation

- [x] 8.1 Replace Typer imports in completions.
- [x] 8.2 Add Cyclopts runtime imports in completions.
- [x] 8.3 Add `typing.Annotated` to completions.
- [x] 8.4 Build completions public command text from the registry.
- [x] 8.5 Convert completions app to `cyclopts.App`.
- [x] 8.6 Convert completions callback to `@app.default`.
- [x] 8.7 Preserve `--output-dir`.
- [x] 8.8 Preserve repeated `--shell`.
- [x] 8.9 Preserve positional paths.
- [x] 8.10 Preserve `--cache`.
- [x] 8.11 Preserve `--no-cache`.
- [x] 8.12 Preserve `--cache-path`.
- [x] 8.13 Preserve `--config`.
- [x] 8.14 Preserve `--config-section`.
- [x] 8.15 Preserve `--log-json`.
- [x] 8.16 Add explicit-options map for completions.
- [x] 8.17 Add or preserve public `run(args)` runtime API.
- [x] 8.18 Keep `_run_cli_completions_check` as runtime owner.
- [x] 8.19 Preserve output-dir default.
- [x] 8.20 Bind completions `main` with `cyclopts_app_main(app)`.

## 9. Completions Runtime Preservation

- [x] 9.1 Preserve runtime namespace coercion.
- [x] 9.2 Preserve repo-root resolution.
- [x] 9.3 Preserve output-root existence behavior.
- [x] 9.4 Preserve generated-output check mode.
- [x] 9.5 Preserve fingerprint-check title.
- [x] 9.6 Preserve cache environment variable.
- [x] 9.7 Preserve cache-path environment variable.
- [x] 9.8 Preserve cache version.
- [x] 9.9 Preserve default cache path.
- [x] 9.10 Preserve cache key.
- [x] 9.11 Preserve fingerprint provider.
- [x] 9.12 Preserve cache value access.
- [x] 9.13 Preserve cache-path value access.
- [x] 9.14 Preserve generation delegate.
- [x] 9.15 Preserve shell list normalization.
- [x] 9.16 Preserve path list normalization.
- [x] 9.17 Preserve CLI file collection for explicit paths.
- [x] 9.18 Preserve CLI file collection for inventory.
- [x] 9.19 Preserve duplicate path filtering.
- [x] 9.20 Preserve completion source filtering.

## 10. Registry And Authority

- [x] 10.1 Add `repo.check.cli.help-contract` to Cyclopts pilot ids.
- [x] 10.2 Add `repo.check.cli.smoke` to Cyclopts pilot ids.
- [x] 10.3 Add `repo.check.cli.completions` to Cyclopts pilot ids.
- [x] 10.4 Mark help-contract registry entry as `cyclopts_app`.
- [x] 10.5 Mark smoke registry entry as `cyclopts_app`.
- [x] 10.6 Mark completions registry entry as `cyclopts_app`.
- [x] 10.7 Update command-plane Cyclopts pilot tests for help-contract.
- [x] 10.8 Update command-plane Cyclopts pilot tests for smoke.
- [x] 10.9 Update command-plane Cyclopts pilot tests for completions.
- [x] 10.10 Update CLI framework policy tuple tests.
- [x] 10.11 Update CLI framework interface tuple tests.
- [x] 10.12 Preserve migration proof gate ids.
- [x] 10.13 Preserve help-exit-code proof gate tool ids.
- [x] 10.14 Preserve shell-completion proof gate tool ids.
- [x] 10.15 Re-run CLI framework checker.

## 11. Focused Tests

- [x] 11.1 Add help-contract Cyclopts entrypoint test for `--write`.
- [x] 11.2 Add help-contract Cyclopts entrypoint test for `--lock-path`.
- [x] 11.3 Add help-contract Cyclopts entrypoint test for `--jobs`.
- [x] 11.4 Add help-contract Cyclopts entrypoint test for `--timeout`.
- [x] 11.5 Add help-contract Cyclopts entrypoint test for config plumbing.
- [x] 11.6 Preserve help semantics extraction tests.
- [x] 11.7 Preserve help contract comparison tests.
- [x] 11.8 Preserve help argv tests.
- [x] 11.9 Preserve help contract worker-count tests.
- [x] 11.10 Add smoke Cyclopts entrypoint test for positional paths.
- [x] 11.11 Add smoke Cyclopts entrypoint test for `--verbose`.
- [x] 11.12 Add smoke Cyclopts entrypoint test for `--jobs`.
- [x] 11.13 Add smoke Cyclopts entrypoint test for `--timeout`.
- [x] 11.14 Add smoke Cyclopts entrypoint test for `--no-version`.
- [x] 11.15 Add smoke Cyclopts entrypoint test for `--cache`.
- [x] 11.16 Add smoke Cyclopts entrypoint test for `--no-cache`.
- [x] 11.17 Add smoke Cyclopts entrypoint test for `--cache-path`.
- [x] 11.18 Add smoke Cyclopts entrypoint test for config plumbing.
- [x] 11.19 Add smoke direct runtime test if missing.
- [x] 11.20 Add completions Cyclopts entrypoint test for `--output-dir`.
- [x] 11.21 Add completions Cyclopts entrypoint test for repeated `--shell`.
- [x] 11.22 Add completions Cyclopts entrypoint test for positional paths.
- [x] 11.23 Add completions Cyclopts entrypoint test for `--cache`.
- [x] 11.24 Add completions Cyclopts entrypoint test for `--no-cache`.
- [x] 11.25 Add completions Cyclopts entrypoint test for `--cache-path`.
- [x] 11.26 Add completions Cyclopts entrypoint test for config plumbing.
- [x] 11.27 Add completions direct runtime test if missing.
- [x] 11.28 Run focused help-contract tests.
- [x] 11.29 Run focused smoke tests.
- [x] 11.30 Run focused completions tests.
- [x] 11.31 Run focused command-plane Cyclopts pilot tests.
- [x] 11.32 Run focused CLI framework tests.
- [x] 11.33 Run focused CLI framework policy tests.
- [x] 11.34 Run focused registry scoped-surface tests if affected.
- [x] 11.35 Record focused test evidence.

## 12. Command Behavior Checks

- [x] 12.1 Run `di-effect repo check cli framework`.
- [x] 12.2 Run `di-effect repo check cli help-contract`.
- [x] 12.3 Rewrite help contract lock if intentional help drift appears.
- [x] 12.4 Re-run `di-effect repo check cli help-contract`.
- [x] 12.5 Run `di-effect repo check cli smoke` on focused migrated paths.
- [x] 12.6 Run `di-effect repo check cli smoke --no-version` on focused migrated paths.
- [x] 12.7 Run `di-effect repo check cli smoke --cache --cache-path <path>` on focused paths.
- [x] 12.8 Run `di-effect repo check cli completions` on focused migrated paths.
- [x] 12.9 Run `di-effect repo check cli completions --cache --cache-path <path>` on focused paths.
- [x] 12.10 Run `di-effect repo check cli completions --shell bash` on focused paths.
- [x] 12.11 Run `di-effect repo check cli smoke` full gate.
- [x] 12.12 Run `di-effect repo check cli completions` full gate.
- [x] 12.13 Confirm generated completion artifacts remain in sync.
- [x] 12.14 Confirm help lock drift is limited to migrated commands.
- [x] 12.15 Confirm smoke inventory still sees migrated commands.

## 13. Repository Gates

- [x] 13.1 Run changed-only module-layout normalization.
- [x] 13.2 Run governed-python layout check.
- [x] 13.3 Run python blank-line layout check.
- [x] 13.4 Run module-layout check without cache.
- [x] 13.5 Run docs fast for changed Markdown files.
- [x] 13.6 Run OpenSpec strict validation.
- [x] 13.7 Run OpenSpec spec-deltas.
- [x] 13.8 Run skill-scan check.
- [x] 13.9 Run skill-proof check with findings as failures.
- [x] 13.10 Refresh skill artifacts if deterministic drift appears.
- [x] 13.11 Re-run skill-scan check after refresh.
- [x] 13.12 Re-run skill-proof check after refresh.
- [x] 13.13 Run skill activation working-tree check.
- [x] 13.14 Run task worktree fast-cached policy.
- [x] 13.15 Re-run focused tests after policy if any formatter changed files.

## 14. Archive Readiness

- [x] 14.1 Mark implementation tasks complete.
- [x] 14.2 Mark registry tasks complete.
- [x] 14.3 Mark test tasks complete.
- [x] 14.4 Mark behavior-check tasks complete.
- [x] 14.5 Mark repository gate tasks complete.
- [x] 14.6 Set OpenSpec task progress to complete.
- [x] 14.7 Re-run docs fast for active OpenSpec files.
- [x] 14.8 Re-run OpenSpec strict validation.
- [x] 14.9 Re-run OpenSpec spec-deltas and confirm archive is requested.
- [x] 14.10 Archive the OpenSpec change.
- [x] 14.11 Run OpenSpec archive-layout.
- [x] 14.12 Run OpenSpec live-spec-diff.
- [x] 14.13 Run OpenSpec spec-deltas after archive.
- [x] 14.14 Run docs fast for archived change and live spec.
- [x] 14.15 Run final task worktree fast-cached policy.

## 15. Repo Closeout Protocol

Archive, commit, primary closeout, `dev`/`master` push, and remote CI observation are executed by
the repository closeout protocol after this completed OpenSpec checklist. They are not modeled as
OpenSpec change tasks because the official archive operation requires the change-local checklist to
be complete before the archive step runs.
