# Delta for data-platform

## ADDED Requirements

### Requirement: Hot Matrix Publication Evidence Is Machine-Readable

Same-host dense alpha, feature, or simulation matrix publication MUST record consumer observations
and carrier candidate evaluations under `NativeHotPathIR` and `HotMatrixPublication` before any
carrier is described as replacing ad hoc `numpy.memmap`.

#### Scenario: consumer observations bind external source evidence

- GIVEN source inspection finds same-host matrix consumers in a private repository
- WHEN the terminal native hot-path proof pack is projected
- THEN the publication contract MUST include consumer-observation records with source ref, observed
  access pattern, consumer boundary, metadata authority, refresh boundary, carrier refs, required
  publication fields, and conclusion
- AND those records MUST identify where shape, dtype, dimensions, universe or calendar version,
  epoch, writer, fence, atomic publish, reader compatibility, freshness, stale-read policy, hash,
  and evidence fields must move out of consumer-side assumptions

#### Scenario: local micro-PoC remains bounded evidence

- GIVEN a local micro-PoC exercises raw `numpy.memmap`, `np.load(..., mmap_mode="r")`, checksum
  parity, and atomic manifest replacement
- WHEN that evidence is referenced by the terminal hot-path proof pack
- THEN the proof pack MUST retain only a bounded `local-poc:` reference and summarized observation
  ids in tracked source
- AND benchmark values MUST remain local relative evidence rather than production SLA
- AND missing local availability of Zarr, PyArrow, safetensors, Rust, or other carrier runtimes MUST
  prevent fresh runtime-support or cross-carrier benchmark claims

#### Scenario: carrier candidates do not become semantic owners

- GIVEN raw mmap, `.npy open_memmap`, Rust mmap or shared memory, safetensors, Arrow IPC mmap, Zarr
  v3, Icechunk, Parquet, or Iceberg are evaluated as hot-path publication carriers
- WHEN their candidate records are validated
- THEN each record MUST state carrier id, candidate role, memory-sharing fit, metadata fit, refresh
  fit, selected or rejected boundaries, required gates, and conclusion
- AND at least one first hot carrier MUST be selected below `HotMatrixPublication`
- AND no carrier candidate MAY claim carrier-level strict `numpy.memmap` upper replacement
- AND Zarr MUST remain a durable governed chunked array carrier rather than the strict same-host
  mmap replacement
- AND raw mmap or `.npy open_memmap` MAY be selected as first hot carrier only while the publication
  protocol remains the semantic upper replacement

#### Scenario: agent capsule keeps proof evidence token-bounded

- GIVEN terminal hot-path proof packs include consumer observations and carrier candidate
  evaluations
- WHEN an agent capsule is built
- THEN it MUST project observation ids, candidate evaluation ids, and selected first-hot carrier ids
  rather than full evidence bodies, raw PoC payloads, benchmark logs, or external source excerpts
