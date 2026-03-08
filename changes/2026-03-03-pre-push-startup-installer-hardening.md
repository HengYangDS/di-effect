# Stabilize Pre-Push Hardening and Startup Installer

## Date

2026-03-03

---

## Summary

Address push-time false negatives caused by volatile CLI metadata checks in `pre-push`,
and add a dedicated startup installer for unattended local scheduler boot registration.

---

## Impacted Modules

- `.githooks/pre-push`
- `scripts/maintenance/harden_collaboration.py`
- `scripts/maintenance/install_local_scheduler_startup.py`
- `scripts/README.md`
- `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`
- `docs/ssot/guides/reference/09_AUTONOMOUS_EXECUTION.md`
- `tests/unit/scripts/test_install_local_scheduler_startup.py`

---

## Spec Delta

- Added this change note for governance/audit trail.

---

## Risks

- None.

---

## Validation

```bash
python -m pytest --no-cov -n 0 \
  tests/unit/scripts/test_install_local_scheduler_startup.py \
  tests/unit/scripts/test_harden_collaboration.py
```

---

## Migration Notes

- None.
