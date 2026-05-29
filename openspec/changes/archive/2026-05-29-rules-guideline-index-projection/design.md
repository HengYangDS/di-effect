# Design: Rules Guideline Index Projection

---

## Context

The current rules/guidelines structure already has one policy owner:
`.config/tooling/repo/agent_guide_contract.toml`.

That policy declares:

- index paths
- decision paths
- metadata paths
- reference paths
- bundle order
- line limits

The check path already validates category closure and bundle order. The docs auto-block path already
owns bounded Markdown projections with a `--check` mode and an apply mode. Reusing that mechanism is
smaller than adding another rules-specific generator.

---

## Decision

Add two docs auto-block renderers:

| Block                        | Target                                                                     | Source                                            |
| ---------------------------- | -------------------------------------------------------------------------- | ------------------------------------------------- |
| `guideline_index`            | [rules/guidelines/README.md][guide-guidelines-index]                       | guideline decision, metadata, and reference paths |
| `guideline_appendices_index` | [rules/guidelines/appendices/README.md][guide-guidelines-appendices-index] | guideline reference paths                         |

Both blocks read `agent_guide_contract.toml` through the existing policy loader and use the target
document headings as link labels. The generated links are shortest useful relative paths from the
target document.

---

## Boundaries

- Keep `agent_guide_contract.toml` as the taxonomy SSOT.
- Keep `di-effect docs auto-blocks` as the projection mechanism.
- Keep `di-effect control-plane check guide` as the rule contract gate.
- Do not make [rules/guidelines/README.md][guide-guidelines-index] or appendix indexes policy
  owners.

---

## Alternatives

- Leave the index hand-maintained: rejected because it keeps a duplicate document list beside the
  policy owner.
- Add a rules-specific generator: rejected because docs auto-blocks already owns bounded Markdown
  projection.
- Generate a flat table: rejected because the long rows are harder to scan than role-grouped links.

[guide-guidelines-appendices-index]: ../../../../rules/guidelines/appendices/README.md
[guide-guidelines-index]: ../../../../rules/guidelines/README.md
