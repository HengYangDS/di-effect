## MODIFIED Requirements

### Requirement: Native Hot-Path Proof Pack Preserves Carrier Role Split

The data platform MUST represent native hot-path target proof as repo-owned contract records that
preserve carrier roles and target-boundary conclusions without implying current provider runtime
support.

#### Scenario: proof pack carries unsupported runtime claims

- GIVEN the native hot-path proof pack is valid
- WHEN agents inspect its unsupported runtime claims
- THEN provider execution, target backend execution, Rust hot-path runtime support, Zarr as strict
  memmap replacement, Arrow or safetensors as mutable ndarray authority, and benchmark-as-SLA claims
  MUST all remain explicitly false
- AND the proof pack MUST preserve those negatives as structured contract fields rather than prose
  only
