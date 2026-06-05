# Delta for data-platform

---

## ADDED Requirements

### Requirement: Native Hot-Path Proof Pack Preserves Carrier Role Split

The data platform MUST represent native hot-path target proof as repo-owned contract records that
separate hot matrix publication semantics from carrier-specific runtime mechanisms.

#### Scenario: proof pack records representative alpha-consumer evidence

- GIVEN BP-034 native hot-path evidence is promoted into a terminal proof pack
- WHEN the proof pack is projected through the terminal architecture contract
- THEN it MUST include representative alpha-reader shapes, reader counts, target consumer count,
  local PoC refs, benchmark observations, carrier decisions, and a publication contract
- AND the benchmark observations MUST be treated as local relative role evidence rather than a
  production SLA claim
- AND the proof pack MUST NOT copy benchmark logs, row samples, array chunks, generated provider
  payloads, or provider session state into tracked source

#### Scenario: carrier roles remain non-overlapping

- GIVEN a native hot-path proof pack records carrier decisions
- WHEN memmap, `.npy open_memmap`, Rust mmap/shared memory, safetensors, Arrow IPC mmap, Zarr v3,
  Icechunk, and Parquet/Iceberg appear in the proof pack
- THEN raw memmap and `.npy open_memmap` MUST remain same-host dense ndarray projection carriers
- AND Rust mmap/shared memory MUST remain a future native handler rail behind parity and benchmark
  proof
- AND safetensors MUST remain an immutable self-contained tensor snapshot carrier
- AND Arrow IPC mmap or Feather MUST remain a tabular columnar handoff carrier
- AND Zarr v3 MUST remain a durable governed chunked N-D array carrier rather than a strict
  `numpy.memmap` replacement
- AND Icechunk and Parquet/Iceberg MUST remain versioned object-store array or durable tabular exit
  carriers rather than hot mutable ndarray owners

#### Scenario: proof pack does not activate target runtimes

- GIVEN the native hot-path proof pack is valid
- WHEN agents or tests inspect current support claims
- THEN provider execution, target backend execution, Rust hot-path runtime support, Zarr as strict
  memmap replacement, Arrow or safetensors as mutable ndarray owner, and benchmark-as-SLA claims
  MUST remain false
- AND runtime activation MUST require a separate adapter or native implementation slice with
  evidence, rollback, and carrier replacement proof
