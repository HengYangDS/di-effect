---
id: CHG-20260303-pre-push-startup-installer-hardening
status: accepted
owner: unassigned
date: 2026-03-03
summary: Address push-time false negatives caused by volatile CLI metadata checks in pre-push,.
links:
  spec:
  decision:
ssot_refs: []
---

# Stabilize Pre-Push Hardening and Startup Installer

---

## Summary

Address push-time false negatives caused by volatile CLI metadata checks in `pre-push`,
and add a dedicated startup installer for unattended local scheduler boot registration.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [.githooks/pre-push](../../../../.githooks/pre-push)
- [scripts/maintenance/harden_collaboration.py](../../../../scripts/maintenance/harden_collaboration.py)
- `scripts/maintenance/install_local_scheduler_startup.py`
- [scripts/README.md](../../../../scripts/README.md)
- `docs/ssot/guides/reference/runbook-registry.md`
- `docs/ssot/guides/reference/autonomous-execution.md`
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

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- None.

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
