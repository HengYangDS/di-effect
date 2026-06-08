# Tasks

---

## Status

- State: archived
- Progress: 8/8 completed
- Last Updated: 2026-06-06

---

## 1. Implementation

- [x] 1.1 Add canonical Ruff wrapper support for an explicit Ruff config path.
- [x] 1.2 Route strict Ruff audit command construction through the canonical Ruff wrapper.
- [x] 1.3 Emit strict Ruff JSON diagnostics through the canonical wrapper and force configured
  excludes for explicit strict-audit scopes.
- [x] 1.4 Include strict Ruff report output paths in cache fingerprints and require the requested
  report artifact before cache-hit skips.
- [x] 1.5 Add a policy-configured non-blocking Ruff advisory strict-audit mode for high-debt
  selectors.
- [x] 1.6 Include Ruff advisory rules and report artifacts in strict-audit and policy preflight
  cache semantics.

## 2. Verification

- [x] 2.1 Add/update unit coverage for Ruff config passthrough, strict audit command assembly, and
  advisory cache behavior.
- [x] 2.2 Run focused Ruff, tests, type checks, strict Ruff audit, OpenSpec, and policy checks.
