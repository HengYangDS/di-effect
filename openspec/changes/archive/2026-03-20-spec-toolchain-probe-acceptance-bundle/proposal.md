---
id: CHG-20260320-spec-toolchain-probe-acceptance-bundle
status: accepted
owner: unassigned
date: 2026-03-20
summary: Upgrade spec toolchain probe into a single actionable acceptance bundle with failure taxonomy and remediation output.
links:
  spec:
  decision:
ssot_refs: []
---

# Spec toolchain probe acceptance bundle

---

## Summary

- Upgrade `scripts.run.run_spec_toolchain_probe` output to schema v2.
- Add per-step `failure_category` and `remediation` fields for direct triage.
- Add top-level `diagnostics` and aggregated `next_actions` to make one JSON report sufficient for troubleshooting.
- Extend unit tests to cover classification and remediation aggregation behaviors.
- Update blueprint docs to declare the probe as the canonical single acceptance entry for OpenSpec/SpecFact CLI verification.
- Update runbook CLI inventory text so `run_spec_toolchain_probe` is described as an actionable acceptance probe (not just reachability).

---

## Why

- Existing probe output only answered reachability and required manual failure interpretation.
- Current execution mode is problem-triggered; troubleshooting must be actionable from one evidence file.
- OpenSpec/SpecFact integration needs a stable, local-first acceptance artifact for fast regression handling.

---

## Validation

- `python -m pytest -q --no-cov tests/unit/scripts/test_run_spec_toolchain_probe.py`
- `python -m scripts.run.run_spec_toolchain_probe --report-json var/artifacts/openspec/spec_toolchain_probe.live.json`
- `python -m scripts.run.run_doc_checks_fast`
- `python -m scripts.run.run_policy --mode fast --changed-only`

---

## Impacted Modules

- [scripts/run/run_spec_toolchain_probe.py](../../../../scripts/run/run_spec_toolchain_probe.py)
- [tests/unit/scripts/test_run_spec_toolchain_probe.py](../../../../tests/unit/scripts/test_run_spec_toolchain_probe.py)
- docs/local-first-decoupling-blueprint/05_TOOL_CAPABILITY_CONTRACT_OPENSPEC_SPECFACT.md
- docs/local-first-decoupling-blueprint/bp-008-execution-wave-status-and-next-batch.md
- docs/ssot/guides/reference/runbook-registry.md

---

## Spec Delta

- None (tooling acceptance/reporting hardening under existing local-first decoupling blueprint).

---

## Risks

- Low: report schema version increased; downstream consumers expecting old shape must tolerate extra fields.

---

## Rollback

- Revert `run_spec_toolchain_probe` to previous payload schema and remove new test assertions.

---

## Migration Notes

- Existing callers remain compatible; the script name and CLI flags are unchanged.
- JSON consumers should treat new fields as additive (`schema_version=2`, `diagnostics`, `next_actions`, per-step triage fields).

---

## Evidence

- `var/artifacts/openspec/spec_toolchain_probe.live.json`
