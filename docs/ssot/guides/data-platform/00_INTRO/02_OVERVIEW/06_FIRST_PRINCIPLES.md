# First Principles

- **Status**: Active
- **Last Updated**: 2026-02-28
- **Reference map**: [Data Platform Overview](../02_OVERVIEW.md)

1. The core is small, stable, and deterministic. Everything else is an extension.
2. Boundaries are explicit. Business errors live in Result; platform errors are exceptions.
3. Code-as-config is the default. Metadata is typed and validated.
4. Separation of concerns is enforced. Scripts, orchestration, and runtime policy stay independent.
5. Integrations are adapters. Optional dependencies never pollute the core.
6. Observability and governance are first-class, not afterthoughts.
