# Route Strict Ruff Through the Canonical Wrapper

## Summary

Route strict Ruff audit execution and non-blocking Ruff advisory diagnostics through
`di-effect repo check quality ruff` instead of invoking a bare `ruff` executable.

## Why

The canonical Ruff wrapper now owns runtime version-drift advisories, CI diagnostic output
selection, artifact output files, and force-exclude behavior. The strict Ruff audit still called
`ruff check` directly, which meant scheduled strict proof could diverge from the default Ruff proof
lane and lose machine-readable diagnostics.

## What Changes

- Add `--ruff-config` passthrough support to the canonical Ruff wrapper.
- Construct strict Ruff audit commands through `di-effect repo check quality ruff check`.
- Emit strict Ruff diagnostics as a JSON report under `var/reports/quality/` by default.
- Force configured Ruff excludes when strict audit passes explicit scope paths.
- Include the requested strict Ruff report path in strict-audit cache fingerprints and require the
  report artifact to exist before a Ruff cache hit may skip execution.
- Add a policy-configured `ruff-advisory` strict-audit mode for high-debt Ruff selectors that writes
  JSON diagnostics and summary reports, then returns success for findings while still failing
  infrastructure errors.
- Compare Ruff advisory summaries against policy-configured total, rule, and path-root budgets so
  existing debt remains visible while regressions fail the strict-audit lane.
- Include advisory rule selectors, report artifacts, and advisory budgets in strict-audit cache
  fingerprints and policy preflight artifact checks.
- Keep the strict audit profile's config file and scope semantics unchanged.

## Capabilities

### New Capabilities

None.

### Modified Capabilities

- `proof-baseline`: subject=strict-ruff-canonical-wrapper; reuse=extend; change=strict Ruff audit
  inherits the canonical Ruff wrapper runtime surface; facet:lifecycle=runtime,validation;
  facet:surface=python,policy,ci

## Impact

- Strict Ruff proof uses the same runtime version and CI-output behavior as the normal Ruff lane.
- Strict Ruff proof produces a CI-archivable JSON diagnostics artifact.
- High-debt Ruff rule families are observable as non-blocking strict-audit artifacts.
- Strict-audit caching no longer skips strict Ruff execution when the requested diagnostics artifact
  is absent.
- Policy preflight no longer skips Ruff advisory execution when the requested advisory artifact is
  absent.
- Direct bare-Ruff divergence is removed from strict audit orchestration.
