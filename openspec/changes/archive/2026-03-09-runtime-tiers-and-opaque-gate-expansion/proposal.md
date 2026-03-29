---
id: CHG-20260309-runtime-tiers-and-opaque-gate-expansion
status: draft
owner: architecture-committee
date: 2026-03-09
summary: Replace an opaque lifecycle doc identifier with semantic runtime-tier naming and expand opaque-stage gate coverage to additional canonical docs.
links:
spec: openspec/specs/README.md#agentic-oriented
decision: docs/dec/accepted/dec-006-enterprise-agentic-control-plane.md
ssot_refs:

  - docs/ssot/core/04/02_LIFECYCLE_DIAGNOSTICS.md
  - docs/ssot/core/04/02_LIFECYCLE_DIAGNOSTICS/09_8_HEALTH_CHECKS_RUNTIME_TIERS.md
  - docs/ssot/guides/data-platform/spec-plan-runner.md
---

# Runtime Tiers Naming and Opaque Gate Expansion

---

## Summary

Promoted semantic naming in lifecycle diagnostics by renaming the health-check section file from an
opaque legacy suffix to `RUNTIME_TIERS`, and expanded the opaque marker guard to cover additional
canonical docs that should not reintroduce opaque stage tokens.

---

## Why

- Opaque stage-number naming in canonical doc paths weakens readability and machine
  interpretability.

- Governance guardrails should protect not only planning docs but also core and guide entrypoints
  that define runtime execution narratives.

- Data-platform runner guidance previously referenced opaque lane shorthand even though canonical
  planning docs already moved to semantic language.

---

## Impacted Modules

- `docs/ssot/core/04/02_LIFECYCLE_DIAGNOSTICS.md`
- `docs/ssot/core/04/02_LIFECYCLE_DIAGNOSTICS/09_8_HEALTH_CHECKS_RUNTIME_TIERS.md`
- `docs/ssot/guides/data-platform/spec-plan-runner.md`
- `docs/ssot/_meta/registry.toml`
- `docs/ssot/REGISTRY.md`
- [scripts/checks/check_opaque_stage_markers.py](../../../../scripts/checks/check_opaque_stage_markers.py)

---

## Spec Delta

- Lifecycle diagnostics now links to `09_8_HEALTH_CHECKS_RUNTIME_TIERS.md`.
- Health-check section title and inline code docstring now use `runtime tiers` wording.
- Data-platform runner next-step summary removes opaque shorthand in favor of semantic action
  wording.

- Opaque stage marker gate now includes:

  - `docs/ssot/core/04/02_LIFECYCLE_DIAGNOSTICS.md`
  - `docs/ssot/core/04/02_LIFECYCLE_DIAGNOSTICS/09_8_HEALTH_CHECKS_RUNTIME_TIERS.md`
  - `docs/ssot/guides/data-platform/spec-plan-runner.md`

---

## Risks

- External links to the pre-cutover health-check filename will break.
- Broader opaque marker scope may fail fast if future edits reintroduce opaque shorthand in
  protected docs.

---

## Validation

- `python -m scripts.run.run_markdown_format --check` `docs/ssot/REGISTRY.md`
  `docs/ssot/core/04/02_LIFECYCLE_DIAGNOSTICS.md`
  `docs/ssot/core/04/02_LIFECYCLE_DIAGNOSTICS/09_8_HEALTH_CHECKS_RUNTIME_TIERS.md`
  `docs/ssot/guides/data-platform/spec-plan-runner.md`
  `openspec/changes/archive/2026-03-09-runtime-tiers-and-opaque-gate-expansion/`

- `python -m scripts.checks.check_doc_registry`
- `python -m scripts.docs.generate_ssot_views --check`
- `python -m scripts.checks.check_opaque_stage_markers`
- `pytest --no-cov tests/unit/scripts/test_check_opaque_stage_markers.py tests/unit/scripts/test_run_cutover_stage_rollout.py`
- `python -m scripts.maintenance.run_cutover_stage_rollout --keep-going --env-file .config/env/tools/.env.tools.local`

---

## Rollback

- Revert this change set as one unit.
- Restore the prior health-check file path and corresponding registry entries if external link
  compatibility is required.

---

## Migration Notes

- This change is documentation-only and does not require data migration.
- Consumers with hardcoded links should update references to `09_8_HEALTH_CHECKS_RUNTIME_TIERS.md`.

---

## Evidence

- Cutover rollout report: `var/artifacts/autonomy/cutover_stage_rollout_report.json`
