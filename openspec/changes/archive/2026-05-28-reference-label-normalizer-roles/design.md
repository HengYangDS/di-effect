# Design: Reference Label Normalizer Roles

---

## Decision

Reuse the existing semantic reference-label mechanism. The docs content checker continues to load
generic labels and diagnostic role suggestions from `.config/tooling/repo/doc_native_markdown.toml`;
the normalizer only changes how it chooses visible labels while rewriting long inline links.

The normalizer now follows this order:

1. Classify known repo surfaces into semantic roles such as `authority`, `implementation`, `proof`,
   `registry`, `schema`, `runbook`, `evidence`, `workflow`, `resource`, or `external`.
1. If a target does not match a known surface, use the target's concrete leaf name.
1. If the target is anchor-only or otherwise has no usable leaf, use `section` or `target`.

This keeps construction and validation aligned without creating a second allowlist. The role list in
the native Markdown policy remains advisory for diagnostics rather than a closed vocabulary.

---

## Alternatives

- Add an exception to the checker for normalizer-generated `reference`: rejected because it weakens
  the rule interface and preserves the generic label problem.
- Add a new Markdown policy file for normalizer roles: rejected because the native Markdown policy
  already owns generic labels and suggested role vocabulary.
- Rewrite live archived records: rejected because archived OpenSpec and planning records are
  historical evidence and are intentionally skipped by the live semantic-label check.
