# Proposal: Hot Matrix Publication PoC Contract

## Why

BP-038 correctly states that `numpy.memmap` should not be the terminal architecture target, and that
Zarr is not a strict same-host mmap replacement. The remaining gap is that the conclusion still
depends too much on prose and prior local PoC references.

The repository needs a compact machine-readable proof layer that records real consumer observations
from a private repository, current local micro-PoC evidence, and carrier candidate evaluations under
`HotMatrixPublication`.

## What Changes

- Extend the native hot-path publication contract with consumer-observation records.
- Extend the publication contract with carrier-candidate evaluation records.
- Project the new evidence through the terminal proof pack and agent capsule using id-only capsule
  summaries.
- Add focused tests proving the upper replacement is the governed publication protocol, not Zarr,
  safetensors, Arrow IPC, raw mmap, or `.npy open_memmap` alone.

## Non-Goals

- No activation of Zarr, safetensors, PyArrow, Rust, shared-memory, or production provider runtimes.
- No tracked raw benchmark logs, row samples, array chunks, or generated PoC payloads.
- No dependency or requirements change.
- No rewrite of existing memmap runtime IO.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: subject=hot-matrix-publication-poc-contract; reuse=extend; change=the hot matrix
  publication proof pack records external consumer observations and carrier-candidate evaluations so
  memmap replacement decisions are governed by `NativeHotPathIR`, `HotMatrixPublication`, evidence,
  and Chronicle boundaries; facet:surface=schema; facet:lifecycle=validation;
  facet:authority=repo-local

## Impact

- `packages/di-effect-contracts/src/di_effect_contracts/repo/proofs/hot_path/`
- Path:

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal/hot_path_proof_pack.py
  ```

- Path:

  ```text
  packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal/agent_capsule.py
  ```

- `tests/unit/di_effect_contracts/test_hot_path_proof_pack.py`
- `tests/unit/di_effect_tooling/repo/architecture/runtime/test_terminal_contract.py`
- `tests/unit/di_effect_tooling/repo/architecture/runtime/test_terminal_capsule.py`
- `openspec/specs/data-platform/spec.md`
