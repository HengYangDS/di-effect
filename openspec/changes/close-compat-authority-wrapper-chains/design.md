# Design: close-compat-authority-wrapper-chains

---

## Context

The new compatibility-authority checker already rejects direct passthrough wrappers to canonical
compatibility authorities, but it originally stopped at one function boundary. That left a narrow
false-negative case where a module could keep a second alias that forwards to an allowlisted
wrapper rather than directly to the canonical authority.

The remaining implementation work is local-first and small, but it crosses policy, proof logic,
and several runtime call sites, so a lightweight design note keeps the intent explicit.

---

## Goals / Non-Goals

**Goals:**

- Resolve same-module passthrough chains to their canonical compatibility authority.
- Make each retained alias explicit in policy rather than implicitly protected by another wrapper.
- Prefer `pmap` over `to_pmap` at touched call sites and docs.

**Non-Goals:**

- Remove the `to_pmap` alias entirely.
- Introduce a new live capability or proof-lane family.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:
  - Active change artifacts under `openspec/changes/close-compat-authority-wrapper-chains/`
  - Live capability spec under `openspec/specs/layer-direction/spec.md`

- Repo-local extensions retained:
  - `.config/tooling/repo/compat_capability_authority.toml`
  - `scripts/checks/check_compat_capability_authority.py`

- Rejected parallel workflow:
  - Leaving chain wrappers to reviewer judgment alone. That was rejected because the initial proof
    contract would still permit silent second aliases through one allowlisted hop.

---

## Decisions

- Model wrapper detection in two phases: capture same-module passthrough targets, then resolve each
  function through any local wrapper chain until it reaches a canonical authority or stops.
- Keep `pmap` and `to_pmap` as explicit exceptions for the `map_backend` capability while preferring
  `pmap` in touched runtime code and documentation.

---

## Risks / Trade-offs

- More aggressive wrapper resolution could over-classify helper chains.
  Mitigation: only same-module passthrough functions participate, and explicit allowlists still
  remain available.

---

## Migration Plan

- Land the checker refinement, policy exception, and touched call-site cleanup together.
- Validate through targeted tests and the direct compatibility-authority checker before commit.

---

## Open Questions

- Whether `to_pmap` should eventually be fully removed instead of retained as an explicit alias
  remains open.
