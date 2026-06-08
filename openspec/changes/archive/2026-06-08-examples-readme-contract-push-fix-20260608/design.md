# Design: Examples README Contract Push Fix

## Decision

Update `examples/README.md` to match the declared root-specific heading contract instead of
changing the document contract or generated catalog matrix.

## Rationale

The live `document-lifecycle` spec and `docs/_meta/contracts.toml` already agree on the required
heading structure. The document carried the right subject content, but the headings were not exposed
in the contract shape. Reordering and retitling the narrative keeps the existing authority chain
intact.
