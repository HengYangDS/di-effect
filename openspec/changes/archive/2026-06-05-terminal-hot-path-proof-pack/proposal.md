# Proposal: Terminal Hot-Path Proof Pack

---

## Why

BP-034 already records the native hot-path ruling in prose, and the local PoC pack under
`/tmp/di-effect-framework-poc/results/` contains concrete memmap, Zarr, Arrow IPC, and safetensors
evidence. That evidence can still disappear into chat context or be reinterpreted as "Zarr
everywhere" versus "memmap forever" without a tracked proof record.

This change promotes the bounded PoC conclusions into a machine-readable terminal proof pack. The
goal is to preserve the carrier role split, alpha-consumer shape facts, and current-support
boundaries without copying benchmark logs, array chunks, or provider payloads into the repository.

---

## What Changes

In scope:

- Add shared native hot-path proof-pack contract records under `di-effect-contracts`.
- Add a terminal proof-pack projection for BP-034's hot matrix publication role split.
- Extend the terminal architecture contract payload with hot-path proof packs.
- Add tests that prove carrier roles stay non-overlapping and Zarr is not treated as a strict
  `numpy.memmap` replacement.
- Add OpenSpec deltas for data-platform hot-path proof semantics and agent-facing bounded envelope
  context.

Out of scope:

- No provider execution or runtime activation.
- No dependency additions for Zarr, PyArrow, safetensors, Rust, Icechunk, Pants, Dagger, or other
  target frameworks.
- No production SLA claim from the local benchmark numbers.
- No copy of `/tmp` PoC JSON files or benchmark logs into tracked source.

---

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `data-platform`: subject=terminal-hot-path-proof-pack; reuse=extend; change=record
  target-proof-only hot-path carrier role split; facet:lifecycle=authoring,validation;
  facet:surface=schema; facet:authority=repo-local; facet:consumer=agent
- `agent-surface-contracts`: subject=terminal-hot-path-proof-pack-envelope; reuse=extend;
  change=require native hot-path proof packs to preserve bounded artifact envelope context rather
  than embedding logs, arrays, provider payloads, or hidden session state;
  facet:lifecycle=authoring,validation; facet:surface=schema; facet:authority=repo-local;
  facet:consumer=agent

---

## Impact

- Affected code/tests:

  - `packages/di-effect-contracts/src/di_effect_contracts/repo/proofs/hot_path.py`
  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal/hot_path_proof_pack.py
    ```

  - Path:

    ```text
    packages/di-effect-tooling/src/di_effect_tooling/repo/architecture/runtime/terminal_contract.py
    ```

  - `tests/unit/di_effect_contracts/test_hot_path_proof_pack.py`
  - `tests/unit/di_effect_tooling/repo/architecture/runtime/test_terminal_contract.py`

- Interfaces, migrations, or operational risks:

  - Terminal architecture payload gains `hot_path_proof_packs`.
  - Existing IR, role membrane, style audit, and artifact envelope shapes remain stable.
  - Proof-pack support claim is `target-proof-only`; it does not promote current provider runtime
    support.
