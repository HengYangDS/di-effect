# Design: Dependency Test SSOT Fix

## Decision

Tests that verify generated dependency projections should read the current owner metadata for the
positive floor and reserve hard-coded literals for retired negative controls.

## Mechanism

Use the existing TOML loader to read `packages/di-effect-adapters/pyproject.toml`, select the
current DuckDB direct dependency, and assert that generated dev requirements include that owner
value.

## Reuse

Reuse the existing dependency requirements test and TOML helper. Do not add a new dependency
registry or update generated requirements.
