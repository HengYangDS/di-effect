# Proposal: Fix Pydoclint Docstring Compliance

---

## Why

Align helper-function docstrings with repository pydoclint rules so full policy can pass without baseline drift.

---

## What Changes

In scope:

- Add missing `Args` and `Returns` sections to private helper docstrings in:

  - [packages/di-effect-tooling/src/di_effect_tooling/git/commands.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/git/commands.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/spec_native.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/spec_native.py)

Out of scope:

- Runtime behavior changes.
- Public API changes.
- Additional refactors beyond docstring shape compliance.

---

## Impact

- Affected specs:

  - [OpenSpec quality-oriented spec group](../../../specs/README.md#quality-oriented)

- Affected code/tests:

  - [packages/di-effect-tooling/src/di_effect_tooling/git/commands.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/git/commands.py)
  - [packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/spec_native.py](../../../../packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/spec_native.py)

- Validation:

  - Keep the targeted checks for this change green before archive.

---

## Design Notes

Update only docstring content for the reported functions, keep signatures and logic unchanged, then validate with pydoclint and full policy.
