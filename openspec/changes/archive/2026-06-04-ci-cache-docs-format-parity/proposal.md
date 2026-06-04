# Proposal: CI Cache Docs Format Parity

---

## Why

Hosted GitLab pipeline 2340 caught mdformat drift in live OpenSpec spec files after local pre-push
had already passed. The late failure had two causes:

- full local policy invoked `di-effect docs format markdown --check --include-ssot` without explicit
  paths, whose default scan covered `docs/` but not live `openspec/specs/`;
- policy preflight cache probes did not expand `--targets-file`, so large changed Markdown scopes
  could compute a cache fingerprint for the target-file path rather than for the files that the
  runtime command would actually scan.

## What Changes

In scope:

- Make `--include-ssot` markdown formatting defaults include live OpenSpec specs.
- Make documentation policy preflight cache probes expand `--targets-file` before fingerprinting.
- Add focused tests for default OpenSpec spec coverage and target-file cache parity.

Out of scope:

- Changing hosted CI YAML templates.
- Reworking pre-push branch policy, Docker shadow execution, or runner capacity.
- Broadening full docs formatting to archived OpenSpec changes.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-lane-execution`: subject=docs-mdformat-cache-parity; reuse=extend; change=local cached
  proof lanes must use the same governed Markdown target closure as docs formatting runtimes;
  facet:surface=docs; facet:lifecycle=validation; facet:authority=repo-local

## Impact

- Affected code:

  - `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/scan_runtime.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/docs/quality/markdown/formatting.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/policy/runtime/preflight/docs.py`

- Validation:

  - focused markdown formatting and docs preflight tests
  - OpenSpec strict validation and spec-delta checks
  - docs fast checks for changed markdown
  - fast-cached policy
