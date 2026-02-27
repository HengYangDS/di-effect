# Layer 4: Advanced Topics

---

## Guidance

### 4.1 Decision Frameworks

#### Trade-off Hierarchy (High weight wins)

| Factor          | Weight | Decision Rule                 | Hard Constraint              |
| --------------- | ------ | ----------------------------- | ---------------------------- |
| Simplicity      | High   | Fewer parts wins              | > 3 components = too complex |
| Maintainability | High   | Understandable in 6mo wins    | > 15 min = refactor          |
| Risk            | High   | Smaller blast radius wins     | System-wide failure = no     |
| Performance     | Medium | Profiled hot path wins        | User lag = must fix          |
| Extensibility   | Medium | Supports next 2 features wins | Locked design = debt         |

#### Refactoring Priority

(See Section 1.1 for formula: `Priority = (Impact x Frequency) / Cost`)

#### Scoring (1-10)

- Impact: cosmetic -> SOLID fix -> architecture
- Frequency: < 10/day -> 1K/day
- Cost: < 1hr -> 8+ hrs

#### Thresholds

> 15: Immediate | 10-15: Schedule | < 10: Defer

### 4.2 Refactoring Strategies

#### 4-Phase Methodology

1. **Understand**: Characterization tests (> 80%), bug patterns, dependency map
2. **Define**: Check SOLID/DRY/MECE (fix if > 2 violations), match patterns (> 30% complexity
   reduction)
3. **Implement**: Single principle/commit, tests green, reversible, < 200 lines diff
4. **Validate**: LOC -20% (DRY), CCN < 10, coupling -30% (DI), test speed < 10% slower

#### Rule of Three

1st -> Concrete | 2nd -> Tolerate | 3rd -> **Abstract**

#### Risk

Low (< 1d) -> Tests green | Medium (1-3d) -> Integration tests + review | High (1-2w) -> Feature
flags + rollout

#### Refactoring Metrics (Track monthly)

##### Coupling Metrics

- Dependency count = distinct first-party module imports (exclude stdlib/third-party).
- Average dependencies per module: < 3 (excellent)
- Circular dependencies: 0 (mandatory)
- Import chain depth (longest first-party chain): \<= 4

##### Extensibility Metrics

- When adding an extension point, add or reuse a Protocol; do not add concrete-only extension
  points.
- Hook coverage >= 80% of lifecycle events (start, success, failure, teardown).
- At least one reference plugin exists for each lifecycle event hook.

##### Code Quality

- Linting errors: 0
- Test coverage: >= 95%
- Type checking: 100% pass rate

### 4.3 API Evolution

#### 4-Phase Model

1. **Add** (v0.5): Keep old + add new side-by-side
2. **Document** (v0.5): Deprecation warnings + migration guide
3. **Deprecate** (v0.6-0.9): 3+ minor versions grace period
4. **Remove** (v1.0): Major version bump, old API deleted

#### Versioning

- MAJOR: breaking changes
- MINOR: new features, backward-compatible
- PATCH: bug fixes
