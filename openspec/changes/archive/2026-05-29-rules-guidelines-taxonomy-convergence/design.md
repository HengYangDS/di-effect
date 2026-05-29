# Design: Rules Guidelines Taxonomy Convergence

---

## Context

The rules tree already has a closed Markdown classification contract. It does not yet distinguish
the internal roles of [guideline documents](../../../../rules/guidelines/) beyond the broad
rule-contract glob.

The stable logical roles are:

| Role       | Meaning                                      | Physical Shape                                                   |
| ---------- | -------------------------------------------- | ---------------------------------------------------------------- |
| entrypoint | Human-facing activation and route selection  | [Development Guidelines](../../../../rules/guidelines.md)        |
| index      | Directory contents and extension discipline  | [Guidelines Index](../../../../rules/guidelines/README.md)       |
| decision   | Durable decision workflow and rule anchors   | decision pages under [guidelines](../../../../rules/guidelines/) |
| reference  | Table-heavy or example-heavy lookup material | [appendices](../../../../rules/guidelines/appendices/)           |
| metadata   | Authoring-shape contract                     | [Document Metadata](../../../../rules/guidelines/metadata.md)    |

---

## Decision

Declare the guidelines taxonomy inside the existing agent guide contract policy. The same policy
will drive:

- guide-check validation for category coverage, category overlap, and size limits;
- guideline bundle source order;
- human-facing entrypoint and directory-index wording.

This keeps the rules authority in one existing SSOT and avoids adding a second registry.

---

## Boundaries

- Do not rename guideline files in this batch. Current ADRs, docs, examples, and archived changes
  link to stable filenames and anchors.
- Shrink `context_rationale.md` into durable anchor summaries rather than moving every old sentence
  into new files.
- Keep appendices as reference-only material; do not promote appendix content into policy truth.

---

## Alternatives

- Rename the whole guidelines tree: rejected because it creates high link churn without proving a
  stronger mechanism.
- Keep bundle ordering in Python constants: rejected because it duplicates physical taxonomy outside
  the rules policy.
- Add another TOML registry: rejected because the agent guide contract already owns rules Markdown
  classification.
