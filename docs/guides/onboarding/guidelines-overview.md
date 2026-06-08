# Guidelines Overview

- **Status**: Active
- **Last Updated**: 2026-05-14
- **Reference map**: [Guidelines](../../../rules/guidelines.md)

This page is a docs-side map to engineering guidelines. The canonical entrypoint is
[rules/guidelines.md](../../../rules/guidelines.md), with focused surfaces under
[rules/guidelines/](../../../rules/guidelines/README.md). Use this page to choose the right
guideline surface, not as a replacement for that surface.

## Guideline Boundary

Guidelines are the engineering decision interface after authority has been resolved. They help
choose placement, implementation shape, naming, metadata, validation scope, and closeout evidence.

Use guidelines to answer:

- where a fact belongs;
- how much abstraction a change justifies;
- how to keep public contracts stable;
- how to write governed Markdown metadata;
- which proof lane is proportional to the change.

They do not replace Tao, ADRs, DECs, OpenSpec specs, or machine policy. When guidelines and a higher
authority conflict, obey the higher authority and fix the lower projection when it is in scope.

---

## Core Surfaces

- [Guidelines](../../../rules/guidelines.md): progressive index and engineering decision rules.
- [Scope and Boundary](../../../rules/guidelines/decision/scope-boundary.md): placement decision
  before editing.
- [Quick Reference](../../../rules/guidelines/decision/quick-reference.md): fast reminders while
  editing.
- [Implementation Reference](../../../rules/guidelines/decision/implementation-reference.md): code
  structure, dependency, and validation details.
- [Context and Rationale](../../../rules/guidelines/decision/context-rationale.md): interpretation
  of tradeoffs.
- [Document Metadata](../../../rules/guidelines/metadata/document-metadata.md): required SSOT
  metadata block shape.
- [Quality Assurance](../../../rules/guidelines/decision/quality-assurance.md): closeout gate
  selection and residual-risk checks.

---

## Working Defaults

- Resolve placement with [Scope and Boundary](../../../rules/guidelines/decision/scope-boundary.md)
  before editing.
- Use [Quick Reference](../../../rules/guidelines/decision/quick-reference.md) for non-negotiables
  while moving.
- Prefer structured APIs, registries, schemas, and command help over ad hoc parsing or copied prose.
- Keep SSOT Markdown native: no MyST or Sphinx directives in `.md` source files.
- Keep the H1 metadata block parser-stable and immediately after the H1.
- Keep prose short enough to expose owner, action, evidence, or stop condition.
- Validate changed scope before broad proof lanes; widen only when the change crosses contracts.

---

## Format Defaults

- Use ATX headings.
- Do not jump heading levels.
- Let the repository normalizer place thematic breaks.
- Avoid tables when a list carries the same information with shorter lines.
- Keep table cells short when a table is the clearest structure.
- Use fenced code blocks for commands and include a language marker.
- Avoid repeating the same SSOT fact across onboarding, rules, and guides.

---

## Related Pages

- [Rules Overview](rules-overview.md)
- [SSOT Documentation Structure](doc-structure.md)
- [Contributing](../../../CONTRIBUTING.md)
