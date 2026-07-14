# Design: Repair Runtime Tool Discovery

---

## Context

The repository command plane runs from a managed Python environment, while the workstation `PATH`
can retain user-global Python entrypoints. A stale global `lint-imports` wrapper selected ahead of
the managed runtime failed before Import Linter could evaluate its contracts.

---

## Goals / Non-Goals

**Goals:**

- Make repository-managed Python proof tools resolve from the active interpreter runtime first.
- Preserve ambient `PATH` resolution for tools not supplied by that runtime.
- Prove that the Import Linter command remains functional with a stale ambient wrapper present.

**Non-Goals:**

- Do not mutate global Python installations, `PATH`, or Homebrew state.
- Do not change Import Linter's public command or contract configuration.
- Do not introduce a tool-specific wrapper, exception, or fallback budget.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - The spec-driven change lifecycle, strict validation, and archive materialization flow.
  - The existing `proof-baseline` capability as the normative owner for proof-runtime behavior.

- Repo-local extensions retained:

  - `find_executable` remains the shared repository command-discovery helper.
  - The managed interpreter sibling directory supplies the deterministic local runtime boundary.

- Rejected parallel workflow:

  - Repairing or deleting the user-global wrapper would be host-specific, outside repository
    authority, and would leave future repository commands vulnerable to the same precedence drift.

---

## Decisions

- Resolve an executable beside the active interpreter before consulting ambient `PATH`. The active
  interpreter is the runtime executing the repository command, so its sibling scripts are the
  closest stable owner of locked Python tooling.
- Retain existing `PATH` lookup as the fallback. This keeps host tools such as Node, Git, and other
  non-runtime binaries discoverable without adding special cases.
- Extend `proof-baseline` instead of creating a tool-discovery capability: the invariant is about
  deterministic proof execution, not a new command-domain owner.

---

## Risks / Trade-offs

- **Risk:** a same-named runtime sibling could supersede a host binary. **Mitigation:** only an
  executable supplied by the active interpreter changes precedence; all absent siblings continue to
  use the existing `PATH` fallback.
- **Risk:** the regression could be limited to Import Linter. **Mitigation:** test the generic
  resolver ordering and smoke the affected public command.

---

## Migration Plan

- Add the resolver and regression tests in the task worktree.
- Run focused tests, the affected Import Linter command, changed-scope policy, and strict OpenSpec
  validation.
- Archive through the official OpenSpec lifecycle, integrate locally, then rerun the full closure
  profile without remote publication.

---

## Open Questions

- None.
