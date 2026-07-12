# Design: CI Quality FBT003 Sphinx Mermaid Option

---

## Context

The documentation-quality CLI retained one true-default Typer option that bypassed the existing
canonical boolean-option builder. That made the local strict Ruff advisory contract for `FBT003`
incomplete even though the budget is zero.

---

## Goals / Non-Goals

**Goals:**

- Route the Sphinx Mermaid `--require-svg/--allow-no-svg` option through the existing `true_option`
  builder.
- Preserve option spelling, default, callback behavior, and help text.
- Prove that the strict advisory budget remains at zero for `FBT003`.

**Non-Goals:**

- Do not change the Sphinx Mermaid artifact-check behavior or its public command shape.
- Do not relax Ruff budgets or add a compatibility wrapper.

---

## Official vs Repo-Local Boundary

- Official OpenSpec surfaces reused:

  - The spec-driven change lifecycle, validation, and archival flow.
  - The existing `proof-baseline` capability as the single normative requirement owner.

- Repo-local extensions retained:

  - `true_option` as the repository-owned Typer boundary helper.
  - The strict Ruff advisory report and zero-budget policy for `FBT003`.

- Rejected parallel workflow:

  - A new documentation-quality capability or one-off option helper would duplicate the established
    CLI and proof-baseline owners without adding a stable boundary.

---

## Decisions

- Reuse `true_option`; it is the canonical owner for true-default boolean Typer options and keeps
  the default keyword-only at repository call sites.
- Extend the existing `proof-baseline` capability with one localized requirement rather than
  creating a new capability because the invariant is a strict-quality proof rule, not a separate
  documentation domain contract.
- Archive only after focused behavior tests, strict Ruff advisory evidence, and strict OpenSpec
  validation pass.

---

## Risks / Trade-offs

- **Risk:** a builder substitution could alter Typer's option declaration semantics. **Mitigation:**
  preserve the exact flag declaration and help text, then run the focused CLI and quality tests.
- **Risk:** the advisory count could remain stale or regress elsewhere. **Mitigation:** run the
  repository strict advisory owner command and require `FBT003` to remain at zero.

---

## Migration Plan

- Validate the recovered `true_option` substitution and the current OpenSpec delta.
- Record the completed tasks and archive the change through the official CLI.
- Integrate the recovered work through the local task closeout workflow after the full changed-scope
  gate passes.

---

## Open Questions

- None.
