# Design: Rules Semantic Reference Keys

---

## Context

The repository already has a native Markdown policy for visible generic link labels such as `source`
and `reference`. That policy is the right SSOT for link semantics, but it does not inspect
reference-style definition keys. As a result, active rules surfaces can still contain definitions
like `[ref-1]: ...` even when the actual target is a directive, runbook, registry, config, example,
or skill.

---

## Decision

Extend the existing native Markdown policy instead of adding a rules-only checker:

| Policy Field                           | Meaning                                                       |
| -------------------------------------- | ------------------------------------------------------------- |
| `generic_definition_label_patterns`    | regexes for placeholder reference keys, starting with `ref-N` |
| `semantic_definition_label_path_globs` | active surfaces where reference keys must be semantic         |

The shared scanner keeps its current visible-label behavior everywhere. It applies reference-key
checks only when the path matches the scoped globs. That allows a measured migration path for large
legacy docs while making active rules and skill entrypoints fail closed.

---

## Boundaries

- Apply the new key rule to `AGENTS.md`, `rules/**/*.md`, and `skills/README.md`.
- Do not broaden the check to every historical or generated document in this batch.
- Keep semantic key names descriptive but compact: `authority-*`, `runbook-*`, `registry-*`,
  `config-*`, `example-*`, `skill-*`, `ledger-*`, and `contract-*`.
- Preserve link targets; only the reference keys and wrapping change.

---

## Alternatives

- Rename or reorganize the whole `rules/guidelines/` tree: rejected for this batch because the
  proven residual is link semantics, not file placement.
- Hard-code `ref-N` rejection inside the guide checker: rejected because native Markdown policy
  already owns link-label semantics.
- Apply the rule to all Markdown immediately: rejected because existing large documentation sets
  still contain historical `[ref-N]` keys, and this batch should not create unrelated migration
  debt.
