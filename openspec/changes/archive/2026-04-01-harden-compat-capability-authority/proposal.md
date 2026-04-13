# Proposal: Harden compat capability authority

______________________________________________________________________

## Why

Repo-local compatibility governance already expects one canonical owner per capability, but that
contract was only implicit in ADR prose and scattered implementation choices. Because there was no
tracked machine-readable authority registry or proof gate, second shared passthrough wrappers could
slip back into governed surfaces without failing locally.

The current worktree already contains the concrete example that exposes the gap:
`di_effect_core.injector.services.async_resolver` added a local `_to_thread(...)` passthrough even
though the canonical shim already lives in `di_effect_core.concurrency.asyncio`. That kind of
indirection weakens grepability, duplicates compatibility ownership, and makes later cleanup rely on
review luck instead of a tracked repository contract.

This change hardens the rule in a local-first way: record the canonical authority for governed
compatibility capabilities, fail redundant wrappers in repo-local proof lanes, resolve same-module
wrapper chains back to the canonical target, and move touched runtime consumers back to the
canonical authority directly.

______________________________________________________________________

## What Changes

In scope:

- add one tracked `compat_capability_authority` policy that records canonical authority kind,
  module, symbols, owner paths, and explicit wrapper exceptions for governed compatibility
  capabilities
- add one repo-local checker that scans governed Python surfaces for exact passthrough wrappers
  around those canonical authorities, resolves same-module wrapper chains to the canonical target,
  and fails stale wrapper allowlist entries
- wire the checker into policy execution and config-layout coverage
- remove the redundant `_to_thread(...)` passthrough in
  `di_effect_core.injector.services.async_resolver` and call the canonical local shim directly
- keep bounded legacy aliases such as `to_pmap(...)` explicit in policy allowlists while moving
  touched governed consumers to the canonical owner (`pmap`)
- update ADRs and repo appendices so the single-authority rule is explicit in tracked governance
  surfaces

Out of scope:

- broad deduplication of every helper that happens to parse TOML or forward parameters
- redesigning `di_effect_compat` module layout or the existing public compatibility API
- auto-retiring non-governed wrappers that are not part of the tracked authority policy

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `layer-direction`: change=governed compatibility capabilities MUST bind to one canonical authority
  and call that owner directly instead of introducing second shared passthrough wrappers; facet:lifecycle=runtime,validation;
  facet:surface=compat,core,script; facet:authority=repo-local
- `proof-baseline`: change=repo-local proof gates MUST load the tracked compatibility-authority
  policy, fail redundant shared wrappers around canonical compat or approved local-shim
  authorities, fail stale wrapper allowlist entries, and keep the config-layout and policy-step
  regression coverage current; facet:lifecycle=validation; facet:surface=cli,policy;
  facet:authority=repo-local

______________________________________________________________________

## Impact

- Affected code/tests:

  - `.config/tooling/repo/compat_capability_authority.toml`
  - `.config/tooling/repo/compat_capability_authority.toml.meta.toml`
  - `.config/tooling/repo/config_layout.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/compat_capability_authority_policy.py`
  - `scripts/checks/check_compat_capability_authority.py`
  - `scripts/run/policy/step_catalog.py`
  - `packages/di-effect-core/src/di_effect_core/injector/services/async_resolver.py`
  - `packages/di-effect-core/src/di_effect_core/collections/pmap.py`
  - `packages/di-effect-core/src/di_effect_core/scope/builder.py`
  - `packages/di-effect-data/src/di_effect_data/pipeline/spec/normalization.py`
  - `packages/di-effect-events/src/di_effect_events/events.py`
  - `packages/di-effect-stream/src/di_effect_stream/scopes/core.py`
  - `packages/di-effect-web/src/di_effect_web/scopes.py`
  - `docs/architecture/implementation-reference/utility-implementations.md`
  - `tests/unit/di_effect_tooling/test_compat_capability_authority_policy.py`
  - `tests/unit/scripts/test_check_compat_capability_authority.py`
  - `tests/unit/di_effect_cli/test_run_policy.py`
  - `tests/unit/scripts/test_check_config_layout.py`
  - `tests/unit/scripts/test_run_policy_steps_scope.py`
  - `openspec/specs/layer-direction/spec.md`
  - `openspec/specs/proof-baseline/spec.md`
  - `openspec/specs/proof-lane-execution/spec.md`

- Interfaces, migrations, or operational risks:

  - governed compatibility capabilities now require explicit authority registration before adding a
    second shared implementation surface
  - stale allowlist entries become proof failures instead of dead exception residue
  - bounded legacy aliases remain explicit through the authority policy instead of hiding as silent
    wrapper chains
  - no remote workflow, MR, or hosted-provider semantics change
