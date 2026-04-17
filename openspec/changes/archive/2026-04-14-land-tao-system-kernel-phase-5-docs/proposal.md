# Proposal: Land Tao System Kernel Phase 5 (Docs Convergence)

## Rationale

Following the Phase 4 package topology convergence, the documentation system contains thousands of broken links and references to retired packages. Phase 5 ensures that the repository truth remains accessible and consistent with the new physical topology.

---

## Scope

- All Markdown files in `docs/`, `packages/`, `scripts/`, and the root directory.
- Metadata registries for documentation.

---

## Impact

- **Consistency**: Docs will match the physical package structure.
- **Hygiene**: Removal of "junk" references and broken links.
- **Governance**: Activation of blocking doc-gates.
