# Add Explicit Local Scheduler Lifecycle Management

## Date

2026-03-04

---

## Summary

Add explicit runtime lifecycle controls for unattended local scheduler operations and improve crash
recovery behavior.

Key outcomes:

- New manager command for explicit `start|stop|status|restart`.
- Graceful stop signaling via stop-file contract with force-kill fallback.
- Stale lock reaping in scheduler startup when lock owner PID is no longer alive.
- Stronger heartbeat/status guidance for operational health checks.
- Added process lifecycle audit command to detect unmanaged detached/background runtime patterns.

---

## Impacted Modules

- `scripts/maintenance/run_local_scheduler.py`
- `scripts/maintenance/manage_local_scheduler.py`
- `scripts/maintenance/audit_process_lifecycle.py`
- `tests/unit/scripts/test_run_local_scheduler.py`
- `tests/unit/scripts/test_manage_local_scheduler.py`
- `tests/unit/scripts/test_audit_process_lifecycle.py`
- `scripts/README.md`
- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`
- `docs/ssot/guides/reference/09_AUTONOMOUS_EXECUTION.md`

---

## Spec Delta

- Added this change note for governance/audit trail.

---

## Risks

- None.

---

## Validation

```bash
python -m ruff check \
  scripts/maintenance/run_local_scheduler.py \
  scripts/maintenance/manage_local_scheduler.py \
  tests/unit/scripts/test_run_local_scheduler.py \
  tests/unit/scripts/test_manage_local_scheduler.py

python -m pytest --no-cov -n 0 \
  tests/unit/scripts/test_run_local_scheduler.py \
  tests/unit/scripts/test_manage_local_scheduler.py
```

---

## Migration Notes

- None.
