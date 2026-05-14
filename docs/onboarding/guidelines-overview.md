# Guidelines Overview

- **Status**: Active
- **Last Updated**: 2026-05-14
- **Reference map**: [Guidelines](../../rules/guidelines.md)

This page is a concise map to the engineering guidelines. The canonical entrypoint is
[rules/guidelines.md](../../rules/guidelines.md), with supporting material under
[rules/guidelines/](../../rules/guidelines/README.md).

## How To Use Guidelines

Guidelines are the engineering decision interface. Use them after resolving authority and before
choosing implementation shape, doc placement, naming, metadata, or validation scope.

They answer questions such as:

- where a fact belongs;
- how much abstraction a change justifies;
- how to keep public contracts stable;
- how to write governed Markdown metadata;
- which proof lane is proportional to the change.

They do not replace Tao, ADRs, DECs, OpenSpec specs, or machine policy. When guidelines and a higher
authority conflict, obey the higher authority and fix the lower projection when it is in scope.

## Core Surfaces

| Surface                                                                        | Use for                                                 |
| ------------------------------------------------------------------------------ | ------------------------------------------------------- |
| [Guidelines](../../rules/guidelines.md)                                        | Progressive index and engineering decision rules        |
| [Quick Reference](../../rules/guidelines/quick_reference.md)                   | Fast reminders while editing                            |
| [Implementation Reference](../../rules/guidelines/implementation_reference.md) | Code structure, dependency, and validation details      |
| [Context And Rationale](../../rules/guidelines/context_rationale.md)           | Why the guidelines exist and how to interpret tradeoffs |
| [Document Metadata](../../rules/guidelines/metadata.md)                        | Required SSOT metadata block shape                      |

## Onboarding Defaults

- Match the existing owner surface before inventing a new one.
- Prefer structured APIs, registries, and schemas over ad hoc parsing.
- Keep docs native Markdown; do not add MyST/Sphinx directives to `.md` files.
- Keep the H1 metadata block parser-stable and immediately after the H1.
- Use concise comments and prose that clarify ownership, action, or stop conditions.
- Validate changed scope before broad proof lanes, then widen only when the change crosses
  contracts.

## Related Pages

- [Rules Overview](rules-overview.md)
- [SSOT Documentation Structure](doc-structure.md)
- [Contributing](contributing.md)
