# Design: close-compat-authority-wrapper-chains

______________________________________________________________________

## Context

The new compatibility-authority checker already rejects direct passthrough wrappers to canonical
compatibility authorities, but it originally stopped at one function boundary. That left a narrow
false-negative case where a module could keep a second alias that forwards to an allowlisted
wrapper rather than directly to the canonical authority.

The current authoritative work also upgrades wrapper exceptions from bare strings to governed
records with owner, reason, and expiry metadata, so the proof baseline can reject anonymous or
stale residue instead of letting it persist indefinitely.

______________________________________________________________________

## Goals / Non-Goals

**Goals:**

- Resolve same-module passthrough chains to their canonical compatibility authority.
- Make each retained alias explicit in policy rather than implicitly protected by another wrapper.
- Require wrapper exceptions to stay reviewable through owner/reason/expiry metadata.
- Prefer `pmap` over `to_pmap` at touched call sites and docs.

**Non-Goals:**

- Remove the `to_pmap` alias entirely.
- Introduce a new live capability or proof-lane family.

______________________________________________________________________

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - Active change artifacts under `openspec/changes/close-compat-authority-wrapper-chains/`
  - Live capability specs under `openspec/specs/layer-direction/spec.md` and
    `openspec/specs/proof-baseline/spec.md`

- Repo-local extensions retained:

  - `.config/tooling/repo/compat_capability_authority.toml`
  - `packages/di-effect-tooling/src/di_effect_tooling/repo/compat_capability_authority_policy.py`
  - `scripts/checks/check_compat_capability_authority.py`

- Rejected parallel workflow:

  - Leaving chain wrappers and exception renewal to reviewer judgment alone. That was rejected
    because the initial proof contract would still permit silent second aliases and unowned
    allowlist residue.

______________________________________________________________________

## Decisions

- Model wrapper detection in two phases: capture same-module passthrough targets, then resolve each
  function through any local wrapper chain until it reaches a canonical authority or stops.
- Keep `pmap` and `to_pmap` as explicit exceptions for the `map_backend` capability while preferring
  `pmap` in touched runtime code and documentation.
- Treat wrapper exceptions as governed records rather than bare strings so proof can reject missing
  ownership, missing reasons, and expiries that are already inside the renewal window.

______________________________________________________________________

## Risks / Trade-offs

- More aggressive wrapper resolution could over-classify helper chains.
  Mitigation: only same-module passthrough functions participate, and explicit allowlists still
  remain available.

______________________________________________________________________

## Migration Plan

- Land the checker refinement, structured exception metadata, and touched call-site cleanup
  together.
- Validate through targeted tests, the direct compatibility-authority checker, and OpenSpec proof
  deltas before commit.

______________________________________________________________________

## Open Questions

- Whether `to_pmap` should eventually be fully removed instead of retained as an explicit alias
  remains open.
