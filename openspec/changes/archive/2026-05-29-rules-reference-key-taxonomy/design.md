# Design: Rules Reference Key Taxonomy

---

## Context

Native Markdown policy already owns visible generic link labels and scoped rejection of placeholder
reference keys. The active reference-key prefix vocabulary is stable and small:

`adr`, `authority`, `config`, `contract`, `decision`, `directive`, `evidence`, `example`,
`external`, `guide`, `implementation`, `ledger`, `planning`, `policy`, `profile`, `proof`,
`registry`, `resource`, `runbook`, `schema`, `skill`, and `workflow`.

That family list belongs with native Markdown link semantics, not in a rules-only checker.

---

## Decision

Add one policy field:

| Field                                | Meaning                                           |
| ------------------------------------ | ------------------------------------------------- |
| `semantic_definition_label_prefixes` | allowed prefixes for active scoped reference keys |

When a document matches `semantic_definition_label_path_globs`, every reference-style link use and
definition must be either:

- rejected by `generic_definition_label_patterns`, or
- accepted as `<prefix>-<meaning>` where `<prefix>` appears in `semantic_definition_label_prefixes`.

Bare keys such as `[policy]` fail because they do not name the policy target.

---

## Boundaries

- Keep the scoped surfaces unchanged: `AGENTS.md`, `rules/**/*.md`, and `skills/README.md`.
- Keep historical docs outside the scoped rule.
- Keep visible link text validation separate from reference-key taxonomy.
- Preserve link targets and only rename the reference key where needed.

---

## Alternatives

- Treat any non-`ref-N` key as semantic: rejected because it accepts vague placeholders.
- Hard-code the prefix list in Python: rejected because the native Markdown policy already owns link
  semantics.
- Apply to all docs immediately: rejected because this batch is about active rule surfaces, not a
  full historical-doc migration.
