# Design

## Decision

Reuse `.config/tooling/repo/doc_native_markdown.toml` as the single policy owner for Markdown
reference-key semantics. The existing runtime already has the correct shape:

- generic visible labels are policy-driven;
- generic definition-key patterns are policy-driven;
- semantic-key prefixes are policy-driven;
- archive path segments are policy-driven;
- docs checks and agent-guide checks reuse the same line scanner.

The mechanism gap is the path scope. This change widens `semantic_definition_label_path_globs` to
active repository surfaces that agents and hosting providers treat as current truth: root project
documents, top-level subsystem READMEs, live OpenSpec specs, active OpenSpec change guidance, and
tracked skill Markdown.

Live OpenSpec specs have an additional guard: `live-spec-diff` normally requires a matching delta
spec for every changed live capability spec. That is correct for capability text, scenario, or
requirement changes. It is too broad for reference-key cleanup because changing `[ref-1]` to
`[implementation-owner]` does not alter the rendered requirement prose.

The guard therefore compares a rendered-prose signature for live specs before requiring a matching
capability delta. The signature strips Markdown link destination metadata and reference-definition
rows, then collapses whitespace. If the rendered prose is unchanged, the edit is treated as
document-lifecycle hygiene. If visible requirement text changes, the existing matching-delta rule
still applies.

## Reference-Key Shape

Accepted reference keys use `<prefix>-<meaning>`, where the prefix comes from the native Markdown
policy taxonomy. The suffix names the stable role or target identity, for example
`implementation-ci-pipeline-control`, `config-format-selection`, `skill-openspec-propose`, or
`runbook-registry`.

This keeps the visible text free to remain human-readable while the hidden reference key still
communicates why the link exists. It also makes duplicate or stale ordinal keys easier to detect in
reviews without adding a second metadata layer.

## Boundary

Archive paths remain excluded by the existing archive skip rule. Broader `docs/**/*.md` enforcement
is intentionally deferred because the current docs tree contains a large legacy inventory of ordinal
keys, including generated and accepted decision records. That migration needs its own
inventory-backed change so it can separate generated projections, decision history, and current
authored guidance without weakening the active-surface gate.

## Reuse

- Reuse `di_effect_tooling.repo.runtime.markdown.reference_labels`.
- Reuse `di-effect docs check content reference-labels`.
- Reuse `di-effect repo openspec check live-spec-diff` as the live-spec lifecycle boundary.
- Reuse docs fast checks and OpenSpec lifecycle validation.
- Reuse the existing prefix taxonomy instead of introducing new style terms.
