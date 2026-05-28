# Design: Rules Link Label Proof Cache

---

## Decision

Semantic link-label validation remains owned by the native Markdown policy and the existing
reference-label validation runtime. The agent guide contract check reuses that runtime for the rule
and agent entrypoint documents it already loads, so rule-interface validation does not grow a second
label parser.

The changed-scope policy graph receives a stable `docs.markdown.reference_labels` step identity.
That identity binds to the same Markdown cache preflight helper family as line breaks, math
formulas, structure, format, and lint. The cache fingerprint includes:

1. the selected Markdown paths;
1. common Markdown scanner inputs;
1. the reference-label validator module;
1. `.config/tooling/repo/doc_native_markdown.toml`.

This preserves fail-closed behavior when the validator or policy changes while allowing stable
successes to skip repeated scans.

---

## Reuse

- Reuse `doc_native_markdown.toml` for generic label and suggestion policy.
- Reuse `docs.content.markdown.reference_labels.validation` for line-level diagnostics.
- Reuse existing policy step identity and preflight cache registration patterns.
- Extend existing unit-test families rather than adding a new checker test tree.

---

## Alternatives

- Add a rules-specific link-label regex: rejected because it would duplicate policy and drift from
  the docs checker.
- Only document the preferred style in `rules/README.md`: rejected because that already exists and
  does not make `control-plane check guide` enforce the rule interface.
- Rewrite all reference-definition ids: rejected as broad churn unrelated to visible link semantics.
