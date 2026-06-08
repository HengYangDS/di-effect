# Design: Examples Hello DI Notebook Content

## Decision

Rewrite the notebook as an authored interactive reference that mirrors the current core DI
quickstart path: register concrete services, resolve a dependency graph, use the resolved service,
then inspect bounded failure cases.

## Rationale

The repository already treats notebooks as interactive references rather than executable proof
gates. A content-only correction should therefore keep proof authority with the cataloged Python
examples and static notebook governance, while making the notebook itself accurate enough for a
first reader.

## Reuse Decision

Reuse the existing `NOTEBOOK_CATALOG` boundary and the existing core DI concepts. Do not introduce a
notebook runner, generated notebook output, or a second quickstart directory.

## Boundaries

- Notebook code may demonstrate the core injector contract.
- Notebook text must not claim production readiness or workflow proof authority.
- Notebook files must remain output-free and execution-count-free.
