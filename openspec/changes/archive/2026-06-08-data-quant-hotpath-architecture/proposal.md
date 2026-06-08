# Proposal: Data Quant Hot-Path Architecture

---

## Why

The terminal architecture now states the target role map for data, quant, lakehouse, native
hot-path, ML, DL, backtest, trading, batch, and stream scenarios. The remaining gap is a compact
capability-rail authority that binds those target roles to current-support wording, carrier
selection, PoC evidence boundaries, and activation gates.

Without that boundary, downstream work can regress into three failure modes:

1. treating one framework as the universal data platform;
1. treating Zarr, Arrow, Ibis, DolphinDB, SeaTunnel, or Rust as semantic owners; or
1. treating memmap performance evidence as permission to keep opaque raw files.

---

## What Changes

In scope:

- Add BP-038 as the capability-rail data, quant, lakehouse, and hot-path activation blueprint.
- Register BP-038 in the active blueprint authority chain.
- Add a data-platform requirement that ties target scenarios, carrier choices, QueryIR roles, and
  native hot-path publication to repo-owned contracts, IR, evidence, and Chronicle boundaries.

Out of scope:

- No dependency promotion or removal.
- No runtime adapter implementation.
- No production support claim for SeaTunnel, DolphinDB, Zarr, Icechunk, Ibis, DataFusion, Rust
  hot-path publication, ML registries, broker execution, or cloud deployment.
- No tracked import of `/tmp/di-effect-framework-poc` data artifacts.

---

## Capabilities

Decide the semantic `subject=` first. One active subject belongs to one owner surface and one active
change at a time. Then make the reuse decision explicit with `reuse=`.

### New Capabilities

No new capabilities.

### Modified Capabilities

- `data-platform`: subject=data-quant-hotpath-architecture; reuse=extend; change=add capability-rail
  target support and hot publication activation boundary; facet:lifecycle=authoring,validation;
  facet:surface=docs,schema; facet:authority=repo-local; facet:consumer=agent,human,hybrid

---

## Impact

- Affected docs:

  ```text
  docs/operations/blueprint/README.md
  docs/operations/blueprint/bp-038-data-quant-hotpath-architecture.md
  ```

- Affected specs:

  ```text
  openspec/specs/data-platform/spec.md
  ```

- Operational risk:

  - Low. This is a docs/spec authority change only.
  - It narrows target support claims and does not activate new runtimes.
