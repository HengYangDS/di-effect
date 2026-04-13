# Proposal: Keep semantic naming exceptions live and exact

______________________________________________________________________

## Intent

Prevent the semantic naming exception registry from turning into a permanent graveyard of stale or
over-broad waivers.

______________________________________________________________________

## Scope

In scope:

- validate that every semantic naming exception still points to a live path;
- validate that every exception still corresponds to an actual forbidden token or shell in the
  current name;
- validate that exception declarations cover all current token and pattern hits, but no more; and
- publish a retirement wave plan for the remaining historical naming exceptions.

Out of scope:

- renaming the historical files in this change;
- adding new exception families or widening existing exception semantics; and
- changing the forbidden token or forbidden shell inventories themselves.

______________________________________________________________________

## Approach

Treat the exception registry as a debt ledger, not as an allowlist dump. The naming gate now proves
that each exception is still live, still needed, and still narrowly scoped to the current filename
or change slug.

______________________________________________________________________

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `document-lifecycle`: change=require semantic naming exceptions to stay live, exact, and
  removable rather than silently persisting after the underlying naming debt disappears;
  facet:surface=docs,openspec,scripts

If one work item spans multiple independent live capability invariants, split it into separate
changes or separately classified change units before implementation.

______________________________________________________________________

## Impact

- Affected code/tests:

  - [scripts/checks/check_non_semantic_naming.py](../../../../scripts/checks/check_non_semantic_naming.py)
  - [tests/unit/scripts/test_check_non_semantic_naming.py](../../../../tests/unit/scripts/test_check_non_semantic_naming.py)
  - [docs/guides/reference/repo-layout.md](../../../../docs/guides/reference/repo-layout.md)
  - [docs/guides/design/design-style-guide.md](../../../../docs/guides/design/design-style-guide.md)
  - [docs/operations/notice.md](../../../../docs/operations/notice.md)
  - `var/evidence/2026-03-27-naming-ssot-audit/exception-retirement-plan.md`

- Interfaces, migrations, or operational risks:

  - Stale exception entries now fail the naming gate instead of accumulating silently.
  - Maintainers get a path-by-path retirement sequence for the remaining historical exceptions.

______________________________________________________________________

## Affected Specs

- [openspec/specs/document-lifecycle/spec.md](../../../specs/document-lifecycle/spec.md)
