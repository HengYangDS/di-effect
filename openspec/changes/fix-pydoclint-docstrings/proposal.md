# Proposal: Fix Pydoclint Docstring Compliance

## Intent

Align helper-function docstrings with repository pydoclint rules so full policy can pass without baseline drift.

______________________________________________________________________

## Scope

In scope:

- Add missing `Args` and `Returns` sections to private helper docstrings in:
  - `packages/di-effect-tooling/src/di_effect_tooling/git/commands.py`
  - `packages/di-effect-tooling/src/di_effect_tooling/mcp/servers/spec_native.py`

Out of scope:

- Runtime behavior changes.
- Public API changes.
- Additional refactors beyond docstring shape compliance.

______________________________________________________________________

## Approach

Update only docstring content for the reported functions, keep signatures and logic unchanged, then validate with pydoclint and full policy.
