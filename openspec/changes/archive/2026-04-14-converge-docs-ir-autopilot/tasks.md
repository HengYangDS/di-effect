# Tasks: Converge Docs, IR, and Autopilot

## Status

- State: archived
- Progress: 15/15 completed
- Last Updated: 2026-04-14

---

## Completed Work

---

## Phase 1: Documentation Convergence (BP-026 Phase 5)

- [x] Migrate all `docs/guides/` to `packages/*/docs/`.
- [x] Update `docs/_meta/registry.toml` with new path prefixes and domain metadata.
- [x] Update `docs/guides/README.md` with package-relative links.
- [x] Regenerate DocOS artifacts (catalog, manifest, toctree, ssot views).
- [x] Fix policy failures in `Check CLI config wiring` and `Check CLI inventory`.

---

## Phase 2: IR Foundation and Canonicalization (ADR-037)

- [x] Improve Rust canonicalizer for recursive sorted JSON stability.
- [x] Implement Substrait logical subset translator in `DuckDBEngineAdapter`.
- [x] Implement `DataFusion` adapter for cross-engine parity tests.
- [x] Verify hash parity across Python and Rust runtimes.

---

## Phase 3: Autopilot and Data Platform Maturity

- [x] Implement generic multi-source fusion in `di_effect_data.fusion`.
- [x] Standardize `AgentPulse` and `TelemetryEvent` models in core.
- [x] Update Coordination Roadmap with Phases 7-9.
- [x] Operationalize Meta-Thinking loop as a mandatory repository policy gate.

---

## Phase 4: Validation and Closure

- [x] Final validation via full policy gates.
- [x] Archive the change.
