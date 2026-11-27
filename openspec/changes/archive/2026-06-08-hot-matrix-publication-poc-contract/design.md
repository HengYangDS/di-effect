# Design: Hot Matrix Publication PoC Contract

## Boundary

The design extends existing native hot-path proof records. It does not add a new storage framework,
new runtime handler, or new semantic owner.

`HotPathPublicationContract` remains the semantic record below `NativeHotPathIR` and above
carrier-specific payloads. The new records answer two questions that prose could not answer
precisely enough:

1. Which real consumer patterns force shape, dtype, universe, epoch, fence, and compatibility into a
   publication manifest?
1. Which carriers fit which boundary, and which ones must not be treated as a strict `numpy.memmap`
   upper replacement?

## Evidence Sources

The change uses two bounded evidence classes:

- `external-local:<private-repository>/...` source refs identify observed consumer code paths that read raw
  memmap, `.npy` mmap, inferred-shape arrays, and dense matrix correlation inputs.
- `local-poc:/tmp/di-effect-hot-matrix-poc-20260608/hot_matrix_publication_micro_poc.json` records
  the current environment micro-PoC for raw memmap, `np.load(..., mmap_mode="r")`, checksum parity,
  and atomic manifest replacement.

The micro-PoC is intentionally not a production SLA. In this environment Zarr, PyArrow, and
safetensors are not installed, so the change does not claim a fresh cross-carrier runtime benchmark
for them. Their role remains the already bounded terminal carrier role plus candidate evaluation.

## Record Shape

`HotPathConsumerObservation` records:

- source ref;
- observed access pattern;
- consumer boundary;
- metadata authority;
- refresh boundary;
- carrier refs;
- required publication fields; and
- conclusion.

`HotPathCarrierCandidateEvaluation` records:

- carrier id;
- candidate role;
- memory sharing fit;
- metadata fit;
- refresh fit;
- whether it is a first hot carrier;
- whether it claims carrier-level strict memmap upper replacement;
- selected and rejected boundaries;
- required gates; and
- conclusion.

Validation requires both record families to be non-empty and rejects any carrier-level strict memmap
upper-replacement claim. The first hot carrier may remain raw mmap or `.npy open_memmap`, but the
upper replacement is the publication protocol.

## Agent Projection

The agent capsule projects only ids and selected first-hot carrier ids. That keeps token cost low
while preserving navigation anchors into the full terminal contract.
