# Proposal: transition-runtime-gate-a-hardening

---

## Why

The transition kernel has moved from design into code, and the previous active changes have been
archived into live specs. The next risk is usability drift: external governance can already run in
observe/advise mode, but users and agents need a stable payload, compact summary, and tracked
external-project fixture before this becomes a dependable Gate A surface.

This change hardens the current current runtime line runtime without promoting mutation, block, auto, rollback,
or P312 target design to current support.

---

## What Changes

In scope:

- archive the completed transition changes and keep live specs as the current OpenSpec truth
- add a stable Gate A external governance payload with schema version, mode posture, runtime support
  flags, evidence refs, and adapter refs
- add compact summary output for `di-effect repo governance external-run`
- add schema versions to filesystem adapter JSON outputs
- add a tracked non-`di-effect` external profile fixture for a quant-like subject
- record the extraction corpus extraction ledger for current-vs-target discipline

Out of scope:

- mutation, block mode, auto mode, rollback, or provider persistence
- P312 package or toolchain activation
- wholesale merge of `task/target-design-extraction corpus`
- SeaTunnel, DolphinDB, OpenMetadata, Pants, Dagger, or other target backend support claims
- MCP projection for the external runtime

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `kernel`: subject=transition-runtime-gate-a; reuse=extend; change=Gate A external governance
  runtime payloads must expose a stable schema, compact summary, evidence and adapter refs, and
  honest supported/unsupported mode posture while keeping mutation unsupported;
  facet:lifecycle=runtime,validation; facet:surface=cli,schema
- `data-platform`: subject=external-quant-governance-fixture; reuse=extend; change=current LTS
  data-platform support must include a tracked external profile fixture that proves observe/advise
  governance over a quant-like subject without claiming unimplemented backend support;
  facet:lifecycle=runtime,validation; facet:surface=docs,cli

---

## Impact

- Affected code/tests:

  - `di-effect repo governance external-run --profile <profile> --filesystem-runtime`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/external/payloads.py`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/external/cli.py`
  - `packages/di-effect-governance/src/di_effect_governance/kernel/adapters/filesystem/*.py`
  - `examples/data_platform/governance/external_runtime_profile/`
  - `tests/unit/di_effect_governance/test_external_cli.py`
  - `tests/unit/di_effect_governance/test_runtime_filesystem_adapters.py`

- Interfaces, migrations, or operational risks:

  - JSON output remains the default and keeps existing top-level fields.
  - New fields are additive: `schema_version`, `runtime`, `adapter_refs`, and nested `evidence`.
  - Summary output is opt-in with `--output summary`.
  - Running the tracked fixture writes local evidence under the fixture root; generated `var/`
    outputs remain untracked runtime artifacts.
