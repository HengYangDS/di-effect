# Layer 5: Quality Assurance

---

## Guidance

### Consolidated Self-Check Questions

#### Purpose

Use this checklist before merge and before refactors. If any item fails, fix it or document an
explicit exception.

#### Design Phase

- [ ] Each component has a one-sentence responsibility line (\<= 120 chars, no "and/or").
- [ ] Abstractions are used in >= 3 call sites (Rule of Three).
- [ ] Public APIs have type hints + Result/Effect contracts + DI markers at boundaries.
- [ ] Compatibility and dependency boundaries are explicit; avoid shim modules that only re-export
  stdlib.

- [ ] Performance/throughput requirements are stated or marked N/A.

#### Architecture Maturity

- [ ] Data flow is documented in SSOT as \<= 5 ordered steps or a single diagram.
- [ ] Change locality: a feature change modifies \<= 2 modules; otherwise add a refactor plan.
- [ ] Module boundaries match the Module Split Strategy; no module exceeds soft threshold without a
  split.

#### Testing Quality

- [ ] Unit tests run without external services or shared state.
- [ ] Coverage >= 95% (line) and >= 90% (branch) on business logic.
- [ ] Critical paths are 100% covered.
- [ ] Mocks/stubs are limited to external boundaries.
- [ ] Each test name or docstring states the behavior under test.

#### Code Quality Audit

- [ ] [RUN-95](../../docs/guides/reference/runbook-registry.md#code-quality-local) layout check
  passes or exception is documented.

- [ ] CCN \<= 10 for all touched functions or refactor/justify.
- [ ] No import-time side effects in library modules.
- [ ] Public APIs meet docstring requirements.
- [ ] Module size is below hard threshold or split applied.

#### Refactoring Readiness

- [ ] Complexity drivers list includes >= 3 objective triggers (e.g., CCN > 10, module size > soft
  threshold, import depth > 4, dependency count > 3).

- [ ] Proposed refactor reduces LOC or CCN by >= 20% and reduces dependency count by >= 1.
- [ ] Risk classification set (low/medium/high) and matching test scope planned.

### Progressive Enhancement Strategy

#### Architectural maturity stages

1. **Foundation** (Rapid validation)

- Goal: Validate ideas quickly
- Approach: Convention over configuration, declarative over imperative
- Success metric: Data flow explainable in 5 minutes

1. **Robustness** (Managing growth)

- Goal: Handle increasing complexity gracefully
- Approach: Domain-driven decomposition, composition over inheritance
- Success metric: Changes localized to single modules

1. **Scalability** (Long-term sustainability)

- Goal: Maintain comprehensibility at scale
- Approach: Observability, immutable infrastructure, versioning
- Success metric: New developers productive within one day

#### Migration trigger

Move to next stage when current approach creates more friction than value.
