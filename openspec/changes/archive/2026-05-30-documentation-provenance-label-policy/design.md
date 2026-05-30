# Design: Documentation Provenance Label Policy

---

## Decision

Use the existing semantic reference-label runtime as the owner. The native Markdown policy already
defines the generic labels (`source`, `reference`), archive exclusions, scoped path selection, and
cache fingerprint input. The new behavior interprets `source:` or `reference:` as the same generic
label problem only when the prefix labels a Markdown link, inline-code path, or path-like
continuation.

---

## Boundaries

- Do not scan code fences, inline code spans, or archived Markdown by default.
- Do not reject ordinary domain prose such as "source of truth" or workflow phrases such as "signal
  source" when no linked/path-like target is present.
- Do not add a second policy file; the existing `.config/tooling/repo/doc_native_markdown.toml`
  remains the policy owner.

---

## Validation

- Focused unit tests cover inline and continuation provenance prefixes, domain prose, code snippets,
  and the default live-document path selection.
- Changed Markdown runs through formatting and reference-label checks.
- Changed-scope policy proves the docs/content gate remains integrated.
