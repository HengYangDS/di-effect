# Change: python312-projection-type-contract

---

## Why

Strict push caught a type-checking gap in the Python 3.12 execution-capsule projection after the
epoch-active continuation landed. The runtime behavior was correct, but the projection helper must
remain statically consumable by the repository type gates so publication does not discover this
late.

## What Changes

- Tighten the Python 3.12 capsule projection helper so mapping normalization is explicit to type
  checkers.
- Add the contract that active epoch capsule refs remain bounded mapping projections accepted by
  static typing gates.

## Capabilities

### Modified Capabilities

- `agent-surface-contracts`: subject=python312-capsule-projection; reuse=extend; change=Python 3.12
  capsule refs must stay bounded and type-checkable
