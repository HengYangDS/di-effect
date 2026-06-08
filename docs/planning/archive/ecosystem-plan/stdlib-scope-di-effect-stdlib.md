---
Status: stable
Date: 2026-04-14
---

# Stdlib Scope (di-effect-stdlib)

- **Status**: Archived
- **Last Updated**: 2026-03-01
- **Reference map**: [Ecosystem Plan (Monorepo + Extensions)](../eco-001-ecosystem-plan.md)

Stdlib provides utilities not required by the runtime semantics. Core must not depend on stdlib to
avoid circular dependency and inflation.

Recommended stdlib modules:

- casting (type conversion)
- typeguards (runtime type checks)
- config (env + file based config + layered merge helpers)
- logging (structured logging helpers)
- context (contextvars helpers)
- headers (header normalization and extraction helpers)
- strategy registry lives in core (`di_effect_core.policy.strategies`)
- ConfigError lives in core exceptions
  ([ADR-007](../../../decisions/adr/accepted/adr-007-exceptions-implementation.md))
- validation primitives and decorators live in core; optional validation adapters live in stdlib

Serde stays in core ([ADR-026](../../../decisions/adr/accepted/adr-026-serialization-strategy.md));
stdlib logging and config helpers reuse core serde and Result utilities where needed.

Optional dependency loader lives in core (`di_effect_core.optional`); stdlib stays focused on
higher-level utilities. Optional extras include python-dateutil, structlog, python-dotenv, dynaconf,
and Pydantic 2. Validation adapters (Pydantic 2, marshmallow) live behind optional extras and do not
replace the canonical stdlib config source and loader surface.
