# Design: CLI Cyclopts JSON Rendering Leaf Migration

---

## Reuse Decision

The migration reuses the existing JSON-rendering policy owner:

- `collect_json_rendering_check_result`
- `compute_json_rendering_fingerprint`
- `compute_json_rendering_repo_state`
- `ScopedIssueCheck`
- `scoped_fingerprint_issue_check_cache`

The new CLI surface is only the command parser and runtime-namespace adapter. It does not introduce
a second JSON-rendering rule owner.

## Parser Boundary

The Cyclopts app owns only public option parsing:

- positional `PATH ...`
- `--changed-only`
- `--base`
- `--head`
- `--targets-file`
- `--config`
- `--config-section`
- `--log-json`

`prepare_cyclopts_callback_args` remains the config/default/log bridge.
`apply_scoped_target_strings` expands `--targets-file` before the scoped collector runs, preserving
the old changed-scope helper behavior.

## Runtime Boundary

`run(args)` remains importable and receives a prepared namespace. It delegates to the existing
`ScopedIssueCheck` lifecycle owner instead of copying scoped result reporting or fingerprint cache
orchestration into the Cyclopts leaf. Tests assert the lifecycle declaration still points at the
JSON-rendering collector, hint, and cache provider from the JSON-rendering surface module.

## Registry And Policy Boundary

The command registry changes only the JSON-rendering command binding from `callable` to
`cyclopts_app`. `.config/tooling/repo/cli_framework.toml` adds the same tool id to the bounded
Cyclopts pilot list. Existing CLI framework checks then block mismatches between policy and
registry.

## Runner Capacity Note

Runner parallelism is an operational setting, not part of this tracked change. The local runner has
capacity 4 under the current 18 CPU / 16 GiB OrbStack VM allocation. Higher runner concurrency
should be paired with a Docker VM memory increase and a restart window before treating it as stable
CI capacity.
