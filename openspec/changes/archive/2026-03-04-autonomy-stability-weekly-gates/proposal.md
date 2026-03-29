---
id: CHG-20260304-autonomy-stability-weekly-gates
status: accepted
owner: unassigned
date: 2026-03-04
summary: Weekly unattended policy gates failed on check_no_shims_or_deprecated because changed-only.
links:
  spec:
  decision:
ssot_refs: []
---

# Stabilize Weekly Autonomous Gates On Dirty Local Branches

---

## Summary

Weekly unattended policy gates failed on `check_no_shims_or_deprecated` because changed-only
scanning compared `merge-base..HEAD` by default, which surfaced historical branch deltas instead
of current local edits. This update keeps explicit `--base` behavior for CI, but defaults local
changed-only scans to staged + unstaged diffs when no base is provided.

The policy step label was also normalized to avoid marker keywords in changed docs/policy text.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/checks/check_no_shims_or_deprecated.py](../../../../scripts/checks/check_no_shims_or_deprecated.py)
- [scripts/run/run_policy.py](../../../../scripts/run/run_policy.py)
- [scripts/README.md](../../../../scripts/README.md)
- [tests/unit/di_effect_cli/test_run_policy.py](../../../../tests/unit/di_effect_cli/test_run_policy.py)

---

## Spec Delta

- Added this change note for governance/audit trail.

---

## Risks

- None.

---

## Validation

```bash
python -m scripts.checks.check_no_shims_or_deprecated --changed-only
python -m pytest tests/unit/scripts/test_check_no_shims_or_deprecated.py \
  tests/unit/di_effect_cli/test_run_policy.py -q -o addopts=""
python -m scripts.maintenance.autonomous_evolve --profile weekly \
  --evidence-tag auto_weekly_verify --fail-on-revisit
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
