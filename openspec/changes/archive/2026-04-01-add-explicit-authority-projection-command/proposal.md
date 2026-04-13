# Proposal: Add explicit authority projection command

## Why

The repository already exposes the split between local runtime mutation and `YouTrack` authority,
and it already contains provider adapters plus a generic state-mirror script. The missing piece was
an explicit, tracked `agents` entry surface for that handoff.

Without that surface, `YouTrack` remained technically supported but operationally underused:

- everyday `agents` commands stayed local-first by design
- provider-backed projection existed only through a separate work-tracking script path
- operators had no narrow, obvious command that said "now project local runtime state into the
  configured authority"

That is a usability and governance gap, not a reason to add hidden dual writes into local commands.

______________________________________________________________________

## What Changes

- Add `python -m di_effect_cli.agents.cli project` as the explicit authority-projection surface for
  local-first agent workflows.
- Keep default behavior as dry-run planning; require `--apply` for provider mutations.
- Reuse the shared state-mirror planning/apply helpers instead of duplicating provider-diff logic.
- Update coordination rules to point operators to `project` for explicit authority writes.

Out of scope:

- implicit provider mutation from `task`, `claim`, `release`, `note`, or `files`
- replacing generic work-tracking mirror scripts
- changing the single-master provider policy away from `youtrack`

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=local-first agent workflows may project local runtime task
  state into the configured authority only through one explicit dry-run-first command surface;
  facet:surface=agents-cli,docs; facet:lifecycle=runtime,closeout; facet:authority=repo-local

______________________________________________________________________

## Impact

- `packages/di-effect-tooling/src/di_effect_tooling/work_tracking/mirror.py`
- `scripts/run/run_work_tracking_state_mirror.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/commands/projection.py`
- `packages/di-effect-cli/src/di_effect_cli/agents/cli_root_commands.py`
- `tests/unit/di_effect_cli/test_agents_projection_commands.py`
- `tests/unit/di_effect_cli/test_agents_cli.py`
- `tests/unit/scripts/test_run_work_tracking_state_mirror.py`
- `rules/agents/agents.md`
- `rules/agents/coordination.md`
