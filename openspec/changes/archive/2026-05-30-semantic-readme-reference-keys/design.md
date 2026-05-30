# Design: Semantic README Reference Keys

---

## Boundary

The repository already owns Markdown link-label semantics through
`.config/tooling/repo/doc_native_markdown.toml` and the shared reference-label runtime. This change
extends that same policy to package and tool README files instead of adding a rules-specific or
docs-specific exception layer.

The batch intentionally targets live README surfaces with operational value:

- `packages/*/README.md`
- `tools/**/*.md`

It does not rewrite planning archives, generated decision projections, or historical archive records
because those surfaces have different preservation semantics and are not the immediate live
activation path.

---

## Decisions

- Reuse the existing semantic key taxonomy.
- Keep visible link-label validation unchanged.
- Keep archive skipping unchanged.
- Fix current README rows directly so the stricter policy is green immediately.

---

## Proof

The closure proof is:

- focused unit coverage for default policy scope
- `di-effect docs check content reference-labels`
- docs fast checks for changed README and OpenSpec Markdown
- OpenSpec validation and archive closeout checks
- changed-scope policy
