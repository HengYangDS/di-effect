# Proposal: Compliance Diff Clock Boundary

---

## Why

Compliance-diff generation builds a derived JSON report, but its report builder obtains
`generated_at` through a stdlib wall-clock helper. That lets report projection code own runtime time
locally instead of receiving it from the core `Clock` boundary.

This change keeps compliance comparison and artifact check/write behavior as projection logic.
Runtime time acquisition moves to the command boundary, and the report builder receives the
generated timestamp explicitly.

## What Changes

In scope:

- Make `build_compliance_diff_report()` require explicit `generated_at`.
- Bind `di_effect_tooling.repo.compliance.reporting.diff.run()` to the core `Clock` boundary when
  constructing compliance-diff report timestamps.
- Preserve canonical `Z` timestamp rendering through the shared UTC formatter.
- Add deterministic unit coverage proving the runtime passes an injected clock timestamp into the
  generated report.

Out of scope:

- No change to compliance report loading, diff calculation, artifact writing, or check-mode
  timestamp preservation.
- No new compliance-diff runtime manager, event publisher, or timestamp helper layer.
- No broad migration of unrelated evidence, Chronicle, telemetry, lock, cache, or duration
  timestamps.

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=compliance-diff-clock-boundary; reuse=extend; change=make
  compliance-diff report generation supply generated time from a core clock bridge;
  facet:lifecycle=authoring,validation,runtime; facet:surface=docs,schema;
  facet:authority=repo-local; facet:consumer=agent,human,hybrid

## Impact

- Affected code:

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/compliance/reporting/diff.py
  tests/unit/di_effect_tooling/repo/compliance/reporting/test_diff.py
  openspec/specs/runtime-readiness/spec.md
  ```

- Interfaces, migrations, or operational risks:

  - `run()` gains a keyword-only `clock` injection point for deterministic tests.
  - `build_compliance_diff_report()` gains an explicit `generated_at` input.
  - Normal command execution uses the existing core `system_clock()` bridge.
