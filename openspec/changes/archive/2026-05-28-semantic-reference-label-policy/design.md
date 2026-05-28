# Design: Semantic Reference Label Policy

---

## Decision

Use the existing `.config/tooling/repo/doc_native_markdown.toml` as the machine owner for semantic
reference-label inputs:

- `generic_labels`: labels that are never acceptable as the entire visible link label.
- `suggested_role_labels`: the preferred role vocabulary used for diagnostics and style guidance.
- `archive_path_segments`: path segments that are treated as historical records for this check.

The checker remains intentionally permissive for concrete labels. It rejects only configured generic
labels after normalization. This preserves the earlier decision not to create a closed label
ontology while moving the anti-pattern and suggested vocabulary into tracked policy.

## Reuse

- Reuse the existing `reference-labels` command and cache key.
- Reuse the existing native Markdown policy file rather than adding another config surface.
- Reuse the existing native Markdown policy helper and strict TOML policy loader.

## Validation Shape

- Unit tests prove default policy loading, custom policy loading, and cache invalidation inputs.
- Documentation checks prove live Markdown still has no configured generic labels.
- OpenSpec validation proves the document-lifecycle requirement owns the behavior.

## Tradeoffs

Keeping the policy in `doc_native_markdown.toml` avoids one more `.config/tooling/repo/*` entity,
but it means that file now owns both native Markdown syntax patterns and the semantic
reference-label anti-pattern. That is acceptable because both are Markdown-content validation
inputs, and the check does not need a broader rules or governance policy.
