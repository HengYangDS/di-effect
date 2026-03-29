---
id: CHG-20260320-dirty-poll-hard-removal
status: accepted
owner: unassigned
date: 2026-03-20
summary: Remove dirty-poll runtime and script path, keeping single-agent cycle as the only default unattended execution trigger.
links:
  spec:
  decision:
ssot_refs: []
---

# Dirty-Poll Hard Removal

---

## Summary

- Removed `dirty_poll` from Temporal schedule management and autonomy-service option forwarding.
- Deleted `scripts/maintenance/run_autonomous_if_dirty.py` and its unit test.
- Removed dirty-poll runtime/env/config wiring from Docker scheduler runtime defaults.
- Removed active documentation/runbook references to dirty-poll polling workflow.
- Archived accepted active changes that still referenced dirty-poll implementation details.

---

## Why

- Dirty polling introduced a second implicit commit trigger path that duplicated unattended cycle capability.
- Poll-based auto-commit caused non-deterministic background commits and operator contention during manual execution windows.
- Removing the path simplifies scheduling semantics and strengthens local-first predictability.

---

## Impacted Modules

- [scripts/maintenance/manage_temporal_schedules.py](../../../../scripts/maintenance/manage_temporal_schedules.py)
- [scripts/maintenance/manage_autonomy_service.py](../../../../scripts/maintenance/manage_autonomy_service.py)
- [tools/autonomy/scripts/run_scheduler.sh](../../../../tools/autonomy/scripts/run_scheduler.sh)
- [tools/autonomy/docker-compose.autonomy-dev.yml](../../../../tools/autonomy/docker-compose.autonomy-dev.yml)
- [.config/env/tools/.env.tools.example](../../../../.config/env/tools/.env.tools.example)
- `scripts/maintenance/run_autonomous_if_dirty.py` (deleted)
- `tests/unit/scripts/test_run_autonomous_if_dirty.py` (deleted)
- [tests/unit/scripts/test_manage_temporal_schedules.py](../../../../tests/unit/scripts/test_manage_temporal_schedules.py)
- [tests/unit/scripts/test_assess_temporal_migration.py](../../../../tests/unit/scripts/test_assess_temporal_migration.py)
- `docs/ssot/guides/reference/runbook-registry.md`
- `docs/ssot/guides/reference/autonomous-execution.md`
- `docs/ssot/guides/reference/repo-governance-operating-model.md`
- `docs/ssot/guides/reference/docker-first-runtime-governance-roadmap.md`
- `docs/ssot/guides/reference/temporal-migration-playbook.md`
- [scripts/README.md](../../../../scripts/README.md)

---

## Spec Delta

- Unattended Temporal job set no longer includes `dirty_poll`.
- Runtime control-plane only schedules:

  - `single_agent_cycle`
  - `learning_tune`
  - `learning_ingest`
  - `learning_memory_maintenance`

- Dirty-poll CLI/runtime flags are removed from schedule manager and autonomy-service wrapper.

---

## Risks

- Low:

  - Operators previously relying on implicit dirty-worktree polling must switch to explicit maintenance commands.

- Mitigation:

  - Keep `single_agent_cycle` and explicit `autonomous_evolve --commit` pathways documented and operational.

---

## Validation

- `python -m pytest -q --no-cov tests/unit/scripts/test_manage_temporal_schedules.py tests/unit/scripts/test_assess_temporal_migration.py`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Rollback

- Revert this change set to restore `dirty_poll` job wiring and deleted script/test files.
- Re-apply previous scheduler job list including `dirty_poll` in runtime env defaults.

---

## Migration Notes

- For explicit unattended commit flow, use `python -m scripts.maintenance.autonomous_evolve --profile <daily|weekly|full> --commit`.
- No data migration is required; only scheduling topology and script surface changed.

---

## Evidence

- Evidence is captured by command outputs listed in `Validation` and corresponding CI artifacts.
