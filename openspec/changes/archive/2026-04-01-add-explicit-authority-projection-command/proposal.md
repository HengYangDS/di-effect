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

---

## What Changes

- Add `di-effect control-plane project` as the explicit authority-projection surface for local-first
  agent workflows.
- Keep default behavior as dry-run planning; require `--apply` for provider mutations.
- Reuse the shared state-mirror planning/apply helpers instead of duplicating provider-diff logic.
- Update coordination rules to point operators to `project` for explicit authority writes.

Out of scope:

- implicit provider mutation from `task`, `claim`, `release`, `note`, or `files`
- replacing generic work-tracking mirror scripts
- changing the single-master provider policy away from `youtrack`

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `control-plane-coordination`: change=local-first agent workflows may project local runtime task
  state into the configured authority only through one explicit dry-run-first command surface;
  facet:surface=agents-cli,docs; facet:lifecycle=runtime,closeout; facet:authority=repo-local

---

## Impact

- `packages/di-effect-tooling/src/di_effect_tooling/work_tracking/sync/mirror.py`
- `packages/di-effect-tooling/src/di_effect_tooling/work_tracking/sync/state_mirror.py`
- Path:

  ```text
  packages/di-effect-cli/src/di_effect_cli/control_plane/commands/operations/authority_sync.py
  ```

- `packages/di-effect-cli/src/di_effect_cli/control_plane/cli_root_commands.py`
- `tests/unit/di_effect_cli/test_control_plane_authority_sync_commands.py`
- `tests/unit/di_effect_cli/test_control_plane_cli.py`
- `tests/unit/di_effect_cli/test_control_plane_authority_sync_commands.py`
- `rules/agents/agents.md`
- `rules/agents/protocol/coordination.md`
