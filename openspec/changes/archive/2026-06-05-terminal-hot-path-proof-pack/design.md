# Design: Terminal Hot-Path Proof Pack

---

## Context

BP-034's terminal architecture separates `CarrierPublicationIR` from `NativeHotPathIR`. The local
PoCs sharpened the boundary:

- raw `numpy.memmap` and `.npy` `open_memmap` preserve true same-host OS mmap semantics for dense
  ndarray consumers, but require governed metadata and publication fences.
- Zarr is stronger for durable governed chunked N-D array artifacts with metadata, but is not a
  strict same-host dense mutable memmap replacement.
- safetensors fits immutable self-contained tensor bundles.
- Arrow IPC mmap or Feather fits tabular columnar handoff.
- Rust mmap/shared memory is a future native hot-path handler rail, not current support.

The repository already has `ArtifactEnvelope` as the bounded agent-facing ref contract and terminal
architecture rows for IR families, framework membranes, and implementation style audits. The proof
pack should extend those surfaces rather than inventing a parallel benchmark artifact format.

---

## Goals / Non-Goals

**Goals:**

- Represent hot-path PoC evidence as compact contract rows.
- Preserve representative alpha-reader shape facts and carrier role decisions.
- Validate that Zarr is not promoted as a strict memmap replacement.
- Validate that proof-pack records do not imply provider execution, target backend execution, Rust
  runtime support, or production SLA support.
- Reuse `ArtifactEnvelope` for agent-facing context bounds.

**Non-Goals:**

- No benchmark runner, provider adapter, native extension, or storage backend.
- No new dependency group or optional dependency activation.
- No general data lakehouse implementation.
- No replacement of existing memmap runtime helpers in this slice.

---

## Evidence Compression

The terminal proof pack records:

- local PoC refs as `local-poc:` references;
- two representative alpha shapes, `(240, 6000)` and `(240, 30000)`;
- eight-reader benchmark settings and row-copy throughput observations;
- the target alpha consumer count of `32`;
- carrier decisions for raw memmap, `.npy open_memmap`, Rust mmap/shared memory, safetensors, Arrow
  IPC mmap, Zarr v3, Icechunk, and Parquet/Iceberg;
- a publication flow from `NativeHotPathIR` through `HotMatrixPublication`, epoch manifest, carrier
  payload, fence or atomic swap, `EvidenceBundle`, and `ChronicleFact`.

It does not store row samples, array chunks, full benchmark logs, generated provider payloads, or
provider session state.

---

## Decisions

- Put reusable row types in `di-effect-contracts.repo.proofs.hot_path`.
- Put BP-034 terminal row selection in
  `di_effect_tooling.repo.architecture.runtime.terminal.hot_path_proof_pack`.
- Keep terminal runtime root module count stable by using the existing `terminal/` subpackage.
- Attach proof packs to `TerminalArchitectureContract` as a fourth evidence band.
- Treat local benchmark numbers as relative role evidence, not production SLA evidence.

---

## Risks / Trade-offs

- Numeric benchmark rows can look like production claims. Mitigation: explicit support claim,
  unsupported runtime claims, local evidence notes, and tests.
- A larger terminal contract payload can increase agent context. Mitigation: payload carries bounded
  refs and compact facts only.
- Carrier rows could be read as mutually exclusive standards. Mitigation: role decisions keep
  boundary, strengths, limitations, and deletion tests explicit.

---

## Migration Plan

- Add shared contract rows and validation.
- Add terminal proof-pack record selection.
- Extend terminal architecture contract and tests.
- Add OpenSpec deltas.
- Run focused tests, Ruff, py_compile, type/layout checks, and OpenSpec validation.

---

## Open Questions

- The future runtime slice still needs a real `HotMatrixPublication` implementation and carrier
  replacement drill. This proof pack only closes the target-proof record.
