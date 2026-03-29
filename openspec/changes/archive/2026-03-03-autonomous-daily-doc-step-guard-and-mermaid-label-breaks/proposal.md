---
id: CHG-20260303-autonomous-daily-doc-step-guard-and-mermaid-label-breaks
status: accepted
owner: unassigned
date: 2026-03-03
summary: Guarded `autonomous_evolve` sync-stage doc mutation steps behind profile doc enablement, so `daily`/`weekly` no longer execute heavy doc mutation in sync when `docs=False`.
links:
  spec:
  decision:
ssot_refs: []
---

# Autonomous Daily Doc-Step Guard And Mermaid Label Breaks

---

## Summary

- Guarded `autonomous_evolve` sync-stage doc mutation steps behind
  profile doc enablement, so `daily`/`weekly` no longer execute heavy
  doc mutation in sync when `docs=False`.

- Improved Mermaid long-label detection to treat `<br/>` as explicit
  visual breaks, preventing false positives for intentionally wrapped
  labels.

- Updated an example Mermaid diagram to use wrapped labels that satisfy
  the checker and remain readable.

---

## Why

- Rationale is captured in Summary and Spec Delta.

---

## Impacted Modules

- [scripts/maintenance/autonomous_evolve.py](../../../../scripts/maintenance/autonomous_evolve.py)
- [scripts/maintenance/auto_optimize_docs.py](../../../../scripts/maintenance/auto_optimize_docs.py)
- [scripts/checks/check_mermaid_label_len.py](../../../../scripts/checks/check_mermaid_label_len.py)
- [tests/unit/scripts/test_autonomous_evolve.py](../../../../tests/unit/scripts/test_autonomous_evolve.py)
- [tests/unit/scripts/test_auto_optimize_docs.py](../../../../tests/unit/scripts/test_auto_optimize_docs.py)
- [tests/unit/scripts/test_check_mermaid_label_len.py](../../../../tests/unit/scripts/test_check_mermaid_label_len.py)
- [examples/README.md](../../../../examples/README.md)

---

## Spec Delta

- Operational contract refinement: sync-stage document mutation is now
  contingent on profile docs enablement.

- Mermaid label-length contract refinement: effective label length is
  computed per visible line segment split by `<br/>`.

---

## Risks

- Mermaid label detection now depends on HTML break-tag conventions
  (`<br>` / `<br/>`); nonstandard line break encoding may still be
  counted as long labels.

- Daily/weekly runs now avoid sync-stage doc mutation by default, which
  reduces churn but also reduces automatic doc tidying frequency.

---

## Validation

- Tests:

  ```text
  pytest --no-cov \
    tests/unit/scripts/test_discover_refactor_opportunities.py \
    tests/unit/scripts/test_sync_refactor_opportunity_tasks.py \
    tests/unit/scripts/test_run_destructive_refactor_lane.py \
    tests/unit/scripts/test_run_agentic_workflow.py \
    tests/unit/scripts/test_auto_optimize_docs.py \
    tests/unit/scripts/test_autonomous_evolve.py \
    tests/unit/scripts/test_check_mermaid_label_len.py
  ```

- Policy:

  ```text
  python -m scripts.run.run_policy --changed-only
  ```

- Daily sync smoke:

  ```text
  python -m scripts.maintenance.autonomous_evolve \
    --profile daily \
    --skip-policy \
    --skip-tests \
    --skip-maintenance \
    --evidence-tag auto_daily_sync_smoke \
    --stop-on-failure
  ```

---

## Rollback

- Revert corresponding implementation commit(s), then rerun validation.

---

## Migration Notes

- No user-facing migration required.
- For operators who need doc mutation in periodic runs, use
  `--profile full` (or set profile docs to true).

---

## Evidence

- Validation evidence is tracked via the commands listed in `Validation` and CI artifacts.
