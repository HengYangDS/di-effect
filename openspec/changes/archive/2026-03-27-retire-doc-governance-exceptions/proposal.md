# Proposal: Retire stale documentation governance exceptions

______________________________________________________________________

## Intent

Reduce lingering documentation-governance waivers by splitting oversized authored guides, clearing
empty path exemptions, and pruning naming or size exceptions that no longer correspond to live
documents.

______________________________________________________________________

## Scope

In scope:

- split oversized documentation into focused companion documents while preserving stable source
  anchors in the original files;
- retire the docs-root size path exemptions once the affected documents no longer require them;
- remove stale filename-based size exemptions that no longer resolve to governed documents; and
- shrink the doc naming exception list to the remaining live convention filename.

Out of scope:

- changing documentation size thresholds;
- redesigning the general naming patterns for governed docs; and
- splitting unrelated soft-limit documents that are not part of the current exception list.

______________________________________________________________________

## Approach

Reuse the existing documentation policy surfaces. Extract appendix-heavy sections into new companion
documents, leave redirect-style stubs in the original documents so inbound links keep working, and
refresh the tracked policy inputs and focused tests so the exception list reflects only live debt.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: change=doc size and naming exception inputs must retire stale entries once
  governed docs are restructured or legacy convention filenames disappear

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - `docs/.size_exemptions.txt`
  - [.config/tooling/repo/doc_size.toml](../../../../.config/tooling/repo/doc_size.toml)
  - [.config/tooling/repo/doc_naming.toml](../../../../.config/tooling/repo/doc_naming.toml)
  - [scripts/checks/check_doc_naming.py](../../../../scripts/checks/check_doc_naming.py)
  - [tests/unit/scripts/test_check_doc_naming.py](../../../../tests/unit/scripts/test_check_doc_naming.py)
  - [docs/architecture/framework-overview.md](../../../../docs/architecture/framework-overview.md)
  - [docs/architecture/framework-overview-quick-start-and-examples.md](../../../../docs/architecture/framework-overview-quick-start-and-examples.md)
  - [docs/architecture/lifecycle-and-diagnostics.md](../../../../docs/architecture/lifecycle-and-diagnostics.md)
  - [docs/architecture/lifecycle-and-diagnostics-health-checks.md](../../../../docs/architecture/lifecycle-and-diagnostics-health-checks.md)
  - [docs/guides/data-platform/README.md](../../../../docs/guides/data-platform/README.md)
  - [docs/guides/data-platform/platform-architecture-and-contracts.md](../../../../docs/guides/data-platform/platform-architecture-and-contracts.md)

- Interfaces, migrations, or operational risks:

  - Stable source anchors remain in the original docs so existing inbound links keep working.
  - Doc size warnings may remain for large overview docs, but the path-based waiver set is retired.

______________________________________________________________________

## Affected Specs

- [openspec/specs/document-lifecycle/spec.md](../../../specs/document-lifecycle/spec.md)
