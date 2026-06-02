# Design: CLI Cyclopts Boundary Path Leaf Test Coverage

---

## Decision

Keep the behavioral split introduced by the Cyclopts migration:

- `main` is the public Cyclopts app entrypoint.
- `_CHECK` is the semantic `RootIssueCheck` declaration.

The focused path-scope regression test should patch `_CHECK` and still invoke `main`, proving both
the wrapper and the semantic collector adapter in one test without reintroducing a callable facade.

## Reuse Decision

- `reuse=extend`: reuse the existing `patch_declared_check` test helper for `_CHECK`.
- Do not add a new test helper or compatibility alias for `main`.
- Do not add a production forwarding surface.

## Proof Strategy

Focused proof must cover:

- the old path-scope test passes while invoking `module.main([...])`;
- `test changed --working-tree-scope` catches the previous regression;
- policy spec-delta and fast-cached gates see the test and spec change together.
