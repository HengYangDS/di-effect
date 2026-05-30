# Change: ci-runtime-policy-contract

## Why

Add a repository-owned CI runtime policy check that proves the current Python runtime matrix,
`.config/ci` role layout, optional Pydantic posture, and CLI framework replacement boundary from
their existing SSOT surfaces instead of leaving the facts in scattered tests or operator memory.

Runtime readiness already declares that non-portability CI jobs use the root default Python,
portability jobs use their matrix Python, Pydantic promotion is gated, Cyclopts replacement is
benchmark-gated, and `.config/ci` is role-based. The implementation has most facts in place, but
there is no single command-plane check that ties those policy surfaces to the hosted and emulator CI
YAML projections.

That leaves repeated confusion about whether docs/policy/test jobs should run on Python 3.12 or the
portability range, and whether Pydantic/Cyclopts are intentionally deferred or simply forgotten.

## What Changes

In scope:

- Add a CI runtime policy validator under the existing repository check command plane.
- Reuse current SSOTs:

  - `pyproject.toml` `tool.di_effect.python`
  - `.config/tooling/repo/config_layout.toml`
  - `.config/tooling/repo/optional_dependencies.toml`
  - `.config/tooling/repo/cli_framework.toml`
  - hosted and emulator CI YAML surfaces

- Add focused tests and wire the check into changed-scope policy.

Out of scope:

- Do not move `.config/ci` files that are already in the role-based layout.
- Do not promote Pydantic from optional to required without the specified promotion evidence.
- Do not migrate Typer to Cyclopts in this batch; prove the replacement remains benchmark-gated.
- Do not add a second Python-version SSOT.

## Reuse Decision

- `reuse=extend`: extend the existing config/runtime policy check surfaces and existing policy TOML
  owners.

## Capabilities

### New Capabilities

No new capabilities.

### Modified Capabilities

- `runtime-readiness`: subject=ci-runtime-policy; reuse=extend; change=CI Python defaults,
  portability matrix overrides, Pydantic optionality, Cyclopts replacement gates, and `.config/ci`
  role layout must be verified by one command-plane policy projection without introducing a second
  SSOT; facet:surface=cli,schema; facet:lifecycle=validation
