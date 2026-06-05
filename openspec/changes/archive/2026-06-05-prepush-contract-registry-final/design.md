# Design

---

## Boundary

The fix keeps the contract source unchanged in `docs/_meta/contracts.toml`. The document changes to
match the contract; the contract does not loosen to match drift.

Registry completeness remains scoped to the current DocOS registry payload read by
`iter_registry_documents`. The retired `entries` key is not restored as a compatibility path.

## Proof

- Focused tests cover the root-specific document contract and registry completeness behavior.
- `docs check fast examples/README.md` proves Markdown contract and link health for the changed root
  document.
