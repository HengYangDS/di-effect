# First Principles

- **Status**: Active
- **Last Updated**: 2026-03-01
- **Reference map**: [Data Platform Overview](../02_OVERVIEW.md)

1. The core is small, stable, and deterministic. Everything else is an extension.
1. Boundaries are explicit. Business errors live in Result; platform errors are exceptions.
1. Code-as-config is the default. Metadata is typed and validated.
1. Separation of concerns is enforced. Scripts, orchestration, and runtime policy stay independent.
1. Integrations are adapters. Optional dependencies never pollute the core.
1. Observability and governance are first-class, not afterthoughts.
