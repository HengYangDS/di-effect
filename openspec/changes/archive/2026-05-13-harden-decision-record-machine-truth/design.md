# Design: Harden Decision Record Machine Truth

---

## Context

ADR and DEC records have converged on one canonical decision frontmatter schema. The remaining risk
is not field absence; it is authority ambiguity. If tools read body metadata for generated indexes,
frontmatter is not fully machine-authoritative. If arbitrary field order is allowed, records can
look valid while becoming harder to review and compare. If implementation-link impact text is
generic, the link registry proves reachability but not decision meaning.

---

## Goals / Non-Goals

**Goals:**

- Make frontmatter field order part of the ADR/DEC machine contract.
- Keep exactly one blank line between frontmatter and H1 for stable generated output and review.
- Make generated decision artifacts use frontmatter status, version, change date, and review date.
- Make implementation-link impact rows reject placeholder and generic filler text.
- Bring existing ADR/DEC link registries up to the stricter rule.

**Non-Goals:**

- Do not change decision semantics or introduce new ADR/DEC records.
- Do not make forward implementation links generated; they remain authored because path authority is
  a judgment.
- Do not introduce a second decision-update command surface.

---

## Decisions

- Expose a shared frontmatter parsing helper in the decision frontmatter module so artifact
  generation and validation read the same normalized scalars.
- Keep body metadata validation as a mirror check, not as the source for generated artifacts.
- Treat `Governs ADR-### implementation paths.` and `Governs DEC-### implementation paths.` as
  placeholder impact text, equivalent to `-`, `todo`, or `tbd`.
- Update existing forward impact cells to name the decision title and the bound package/module/spec
  paths.

---

## Risks / Trade-offs

- Generated impact text can be broad when a decision binds a package root. This is still materially
  better than an ID-only placeholder because it names the decision authority and bound path group.
- Enforcing field order is stricter than YAML requires. The gain is review stability and one
  canonical machine shape for primary decision records.

---

## Migration Plan

- Strengthen frontmatter validation and artifact generation.
- Strengthen implementation-link impact validation.
- Rewrite existing generic impact cells.
- Update operating docs and run the full decision-record gate set.

---

## Open Questions

- None.
