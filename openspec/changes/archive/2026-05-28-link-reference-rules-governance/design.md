# Design

## Decision

Treat link text as a semantic contract. A Markdown link label must identify either:

- the concrete target, such as `` [`sync_metadata.py`][ref-1] ``; or
- the target's role in the sentence, such as `[implementation][ref-1]`, `[proof][ref-2]`,
  `[authority][ref-3]`, `[registry][ref-4]`, `[schema][ref-5]`, `[runbook][ref-6]`, or
  `[evidence][ref-7]`.

The prohibited case is placeholder wording where the link text only says `source`. That label tells
readers a link exists but hides why the target is linked.

## Reuse

- Reuse `docs/guides/reference/documentation-style-guide.md` as the human style owner.
- Reuse `rules/README.md` as the rules execution-interface owner.
- Reuse the existing docs content-check command family instead of adding a new linter stack.
- Reuse the existing reference-break normalizer; adjust its generated label only.

## Validation Shape

The check scans selected tracked Markdown text outside fenced code blocks and reports Markdown link
labels whose visible label normalizes to `source`. It does not inspect words such as "source of
truth", "data source", or option names like `--source-provider`, because those are domain terms, not
link-label placeholders.

The normalizer classifies generated continuation references from the target path:

| Target family                                    | Generated label  |
| ------------------------------------------------ | ---------------- |
| `packages/`, `.githooks/`                        | `implementation` |
| `tests/`                                         | `proof`          |
| `system/`, `docs/adr/`, `docs/dec/`, `openspec/` | `authority`      |
| `.config/`, `docs/_meta/`                        | `registry`       |
| `var/`                                           | `evidence`       |
| Everything else                                  | `reference`      |

## Tradeoffs

This change rejects only the generic placeholder instead of enforcing a closed label vocabulary.
That keeps the rule useful without creating a second prose taxonomy that must mirror every domain.
The style guide owns the preferred vocabulary; the check blocks the recurring anti-pattern.
