---
id: CHG-20260318-work-tracking-cutover-hardening
status: accepted
owner: unassigned
date: 2026-03-18
summary: Harden YouTrack cutover gates, adapter fallbacks, and reconciliation alignment.
links:
  spec: specs/active/0008-provider-boundary-and-control-plane-lock.md
  decision:
ssot_refs: []
---

# Work tracking: cutover hardening and gate alignment

## Summary

- Add fallback wiring to derive `DI_EFFECT_YOUTRACK_TOKEN` and `DI_EFFECT_YOUTRACK_URL`
  from `YOUTRACK_MCP_AUTH_HEADER` and `YOUTRACK_MCP_URL` in lock-check, PoC, and reconcile flows.
- Add YouTrack adapter query fallback from tag-filter query to project query with marker-based filtering.
- Remove hard dependency on YouTrack tag entity mutation for create/update/transition payloads.
- Add metadata-based fallback parsing for `status/scope/priority` from issue descriptions.
- Align changed scripts with CLI config wiring and Python 3.6 typing compatibility.
- Harden `work_tracking/tasks.py` dynamic-callable typing and safe integer parsing to satisfy mypy gates.
- Refactor `run_agentic_workflow.py` runtime command construction into provider-based builders
  (`init/execution/commit`) to improve future runtime-provider pluggability.
- Add a minimal non-`decp2` runtime prototype (`noop`) behind runtime-provider contracts while
  preserving existing fallback/default behavior.
- Upgrade `gitlab` from fallback-only runtime selection to a real runtime provider adapter
  (`init/execution/commit` builders) using existing provider-agnostic scripts and evidence outputs.
- Add runtime-provider coverage tests for unknown-capability fallback, unsupported init/execution
  semantics, missing builder signaling, and summary/weekly-metrics field completeness.
- Add daily reconcile archiver script to produce timestamped snapshots, stable latest output,
  and NDJSON history index for scheduler integration.
- Regenerate related inventories/completions/docs artifacts required by policy gates.

---

## Why

- Local-first cutover must remain runnable when `.env` placeholders are not yet replaced.
- YouTrack local instances may reject tag query/tag mutation semantics; marker-based behavior is required for portability.
- Policy gates must stay green under strict readiness and reconcile enforcement.

---

## Impacted Modules

- packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks.py
- scripts/checks/check_work_tracking_control_plane_lock.py
- scripts/run/run_work_tracking_dual_track_reconcile.py
- scripts/run/run_work_tracking_daily_reconcile.py
- scripts/run/run_work_tracking_cutover_dry_run.py
- scripts/run/run_youtrack_channel_poc.py
- scripts/run/run_agentic_workflow.py
- packages/di-effect-tooling/src/di_effect_tooling/workflow/runtime_provider.py
- tests/unit/scripts/test_run_agentic_workflow.py
- tests/unit/scripts/test_run_work_tracking_daily_reconcile.py
- tests/unit/di_effect_tooling/test_runtime_provider.py
- docs/local-first-decoupling-blueprint/
- docs/\_generated/
- var/artifacts/work_tracking/

---

## Spec Delta

- `specs/active/0008-provider-boundary-and-control-plane-lock.md`

---

## Risks

- Medium: fallback logic could mask env misconfiguration if diagnostics are ignored.
- Medium: metadata parsing depends on deterministic description format.
- Low: dynamic import path for DECP-2 adapter callables may fail earlier if module paths change.

---

## Validation

- python -m scripts.run.run_work_tracking_dual_track_reconcile --source-provider decp2 --target-provider youtrack --env-file .config/env/tools/.env.tools.local --max-diffs 200 --output-json var/artifacts/work_tracking/dual_track_reconcile.live.json
- python -m scripts.run.run_work_tracking_cutover_dry_run --profile agentic-team --stage plan --source-provider decp2 --target-provider youtrack --env-file .config/env/tools/.env.tools.local --check-live --strict-readiness --continue-on-failure --output-json var/artifacts/work_tracking/cutover_dry_run.live.json
- python -m scripts.run.run_work_tracking_cutover_dry_run --profile agentic-team --stage edit --source-provider decp2 --target-provider youtrack --env-file .config/env/tools/.env.tools.local --check-live --strict-readiness --continue-on-failure --output-json var/artifacts/work_tracking/cutover_dry_run.edit.live.json
- python -m scripts.run.run_work_tracking_cutover_dry_run --profile agentic-team --stage validate --source-provider decp2 --target-provider youtrack --env-file .config/env/tools/.env.tools.local --check-live --strict-readiness --continue-on-failure --output-json var/artifacts/work_tracking/cutover_dry_run.validate.live.json
- python -m scripts.run.run_work_tracking_cutover_dry_run --profile agentic-team --stage release --source-provider decp2 --target-provider youtrack --env-file .config/env/tools/.env.tools.local --check-live --strict-readiness --continue-on-failure --output-json var/artifacts/work_tracking/cutover_dry_run.release.live.json
- python -m scripts.run.run_policy --mode fast --changed-only
- python -m scripts.run.run_policy --mode full
- python -m scripts.run.run_agentic_workflow --profile quick --policy-mode none --test-mode none --docs-mode none --work-provider gitlab --runtime-provider gitlab --mcp-profile gitlab-first --allow-work-provider-unready --no-enforce-mcp-gates --evidence-tag gitlab-runtime-poc --verbose-output
- python -m mypy packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks.py
- python -m pydoclint.main --config pyproject.toml packages/di-effect-tooling/src/di_effect_tooling/work_tracking/tasks.py
- python -m pytest -q --no-cov tests/unit/scripts/test_run_agentic_workflow.py
- python -m pytest -q --no-cov tests/unit/scripts/test_run_work_tracking_daily_reconcile.py
- python -m pytest -q --no-cov tests/unit/di_effect_tooling/test_runtime_provider.py

---

## Rollback

- Revert this change set and restore previous gate behavior.

---

## Migration Notes

- No data migration is required.
- Existing YouTrack issues are compatible; task metadata is read from markers/description when tags are absent.

---

## Evidence

- Live artifacts are written under `var/artifacts/work_tracking/`.
- Policy evidence is captured by `python -m scripts.run.run_policy --mode fast --changed-only` and
  `python -m scripts.run.run_policy --mode full`.
