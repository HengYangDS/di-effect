---
id: CHG-20260319-control-plane-terminology-sweep-and-provider-test-alignment
status: accepted
owner: unassigned
date: 2026-03-19
summary: Sweep active control-plane terminology to remove legacy control-plane v2 phrasing and align provider-resolution tests with policy-driven defaults.
links:
  spec:
  decision:
ssot_refs: []
---

# Control-Plane Terminology Sweep And Provider Test Alignment

---

## Summary

- Replaced active `legacy control-plane v2` wording with neutral `control-plane` terminology across
  `packages/di-effect-cli/src/di_effect_cli/agents/**` module docs/help strings.

- Updated active docs and runbook text to reflect control-plane language and avoid legacy naming
  drift.

- Updated maintenance script help text from `legacy control-plane v2 events` to `control-plane events`.
- Aligned `test_work_tracking_provider.py` defaults/lock expectations to policy-driven provider
  values.

---

## Why

- Complete migration away from legacy control-plane-branded active terminology.
- Reduce naming confusion between legacy implementation labels and current pluggable control-plane
  design.

- Prevent false-negative tests when single-master/default providers change in policy.

---

## Validation

- `python -m ruff format packages/di-effect-cli/src/di_effect_cli/agents scripts/maintenance/discover_refactor_opportunities.py scripts/maintenance/discover_skill_opportunities.py scripts/maintenance/run_destructive_refactor_lane.py scripts/maintenance/tune_skill_sync_policy.py scripts/ops/bootstrap_agentic_team_workspace.py`
- `python -m scripts.run.run_markdown_format docs/CONTRIBUTING.md docs/local-first-decoupling-blueprint/bp-001-current-state-full-picture-plain-language.md docs/local-first-decoupling-blueprint/bp-004-implementation-program-and-legacy-erasure.md docs/local-first-decoupling-blueprint/bp-007-w0-baseline-freeze-conflict-matrix.md docs/release/CHANGELOG.md docs/studies/legacy_control_plane_operating_model_v1.md docs/ssot/guides/reference/legacy-control-plane-unified-baseline.md docs/ssot/guides/reference/runbooks/08_MAINTENANCE_AND_SYNC.md docs/ssot/planning/00/ecosystem-plan/eco-018-multi-agent-coordination-roadmap.md docs/ssot/planning/00/archive/07-enterprise-agentic-master-execution-plan.md scripts/README.md openspec/changes/archive/2026-03-19-control-plane-terminology-sweep-and-provider-test-alignment/`
- `python -m scripts.maintenance.update_doc_auto_blocks`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- [packages/di-effect-cli/src/di_effect_cli/agents/\*\*](../../../../packages/di-effect-cli/src/di_effect_cli/agents)
- [scripts/maintenance/discover_refactor_opportunities.py](../../../../scripts/maintenance/discover_refactor_opportunities.py)
- [scripts/maintenance/discover_skill_opportunities.py](../../../../scripts/maintenance/discover_skill_opportunities.py)
- [scripts/maintenance/run_destructive_refactor_lane.py](../../../../scripts/maintenance/run_destructive_refactor_lane.py)
- [scripts/maintenance/tune_skill_sync_policy.py](../../../../scripts/maintenance/tune_skill_sync_policy.py)
- [scripts/ops/bootstrap_agentic_team_workspace.py](../../../../scripts/ops/bootstrap_agentic_team_workspace.py)
- [tests/unit/di_effect_tooling/test_work_tracking_provider.py](../../../../tests/unit/di_effect_tooling/test_work_tracking_provider.py)
- docs/CONTRIBUTING.md
- docs/local-first-decoupling-blueprint/\*
- docs/ssot/guides/reference/legacy-control-plane-unified-baseline.md
- docs/ssot/guides/reference/runbooks/08_MAINTENANCE_AND_SYNC.md
- docs/studies/legacy_control_plane_operating_model_v1.md
- [scripts/README.md](../../../../scripts/README.md)

---

## Spec Delta

- None (terminology and policy-aligned test expectation updates only).

---

## Risks

- Low: Changes are primarily wording/help-text and policy-aware test expectations.

---

## Rollback

- Revert this change commit and rerun policy/doc gates.

---

## Migration Notes

- Runtime and task provider identifiers remain backward-compatible (`decp2` token unchanged).
- Active operator-facing terminology now uses `control-plane` by default.

---

## Evidence

- [var/reports/compliance/\*](../../../../var/reports/compliance)
- [var/artifacts/autonomy/process_lifecycle_audit.json](../../../../var/artifacts/autonomy/process_lifecycle_audit.json)
