---
apply: always
---

# Development Guidelines

- **Primary Audience:** AI Agents (execution guidance)
- **Secondary Audience:** Human developers (reference)

> **Design Philosophy:** "Transform complexity into simplicity through clear contracts, composable modules, and evolutionary design."

> **Usage Note:** Principle-first; detailed compatibility mappings and operational scripts live in SSOT references.

---

## Table of Contents

- [Scope & Boundary](#scope-boundary)
- [Quick Reference Card](#quick-reference-card)
- [Layer 1: Decision Lookup (AI Agent Quick Reference)](#layer-1-decision-lookup-ai-agent-quick-reference)
  - [1.1 Decision Matrix (Summary)](#11-decision-matrix-summary)
  - [1.2 Before Commit Checklist](#12-before-commit-checklist)
- [Layer 2: Implementation Reference](#layer-2-implementation-reference)
  - [2.1 Structural Patterns (Protocol, ABC, Composition)](#21-structural-patterns-protocol-abc-composition)
  - [2.2 Behavioral Patterns (Strategy, Observer, Adapter)](#22-behavioral-patterns-strategy-observer-adapter)
  - [2.3 Dependency Injection (3-Layer Model)](#23-dependency-injection-3-layer-model)
  - [2.4 Dependency Markers and Parameter Semantics](#24-dependency-markers-and-parameter-semantics)
  - [2.5 Lazy Dependencies and Cycle Breaks](#25-lazy-dependencies-and-cycle-breaks)
  - [2.6 Core Runtime Contracts (Result, Effect, Computation, Injector)](#26-core-runtime-contracts-result-effect-computation-injector)
- [Layer 3: Context & Rationale](#layer-3-context-rationale)
  - [3.1 Code Standards](#31-code-standards)
  - [3.2 Python Idioms](#32-python-idioms)
  - [3.3 Quality](#33-quality)
  - [3.4 Core Principles](#34-core-principles)
  - [3.5 Repo Hygiene & Artifact Policy](#35-repo-hygiene-artifact-policy)
  - [3.6 Documentation & SSOT](#36-documentation-ssot)
  - [3.7 Package Metadata & Dependency Policy](#37-package-metadata-dependency-policy)
  - [3.8 CLI Conventions & Config Precedence](#38-cli-conventions-config-precedence)
- [Layer 4: Advanced Topics](#layer-4-advanced-topics)
  - [4.1 Decision Frameworks](#41-decision-frameworks)
  - [4.2 Refactoring Strategies](#42-refactoring-strategies)
  - [4.3 API Evolution](#43-api-evolution)
- [Layer 5: Quality Assurance](#layer-5-quality-assurance)
  - [5.1 Consolidated Self-Check Questions](#51-consolidated-self-check-questions)
  - [5.2 Progressive Enhancement Strategy](#52-progressive-enhancement-strategy)
- [Appendix A: Compatibility Matrix](#appendix-a-compatibility-matrix)
- [Appendix B: Artifact Paths](#appendix-b-artifact-paths)
- [Appendix C: Operational Flags & Commands](#appendix-c-operational-flags-commands)
- [Appendix D: SSOT Reference Map](#appendix-d-ssot-reference-map)
- [Appendix E: Project Example Snippets](#appendix-e-project-example-snippets)
- [Appendix F: Full Decision Matrix (Reference)](#appendix-f-full-decision-matrix-reference)
- [Appendix G: Glossary](#appendix-g-glossary)

---

## Scope & Boundary

- **Purpose:** Principle-first guidance for agents and developers in this repo.
- **Focus:** Stable design heuristics, decision frameworks, and project contracts.
- **Placement:** Transient operational detail lives in SSOT or appendices.
- **Conflict rule:** SSOT is authoritative; these guidelines explain how to decide and apply.
- **Reading order:** principles -> quick reference -> decision matrix -> patterns -> standards/quality -> advanced -> QA -> appendices.
- **Appendices:** Project-specific tables live in appendices to keep the main flow general.
- **Belongs here:** stable principles, cross-cutting constraints, decision thresholds, and design contracts.
- **Belongs in SSOT/runbooks:** volatile commands, full registries, version pins, and environment-specific steps.
- **Change rule:** If a rule changes with tooling or ops, move it to SSOT and reference it here.

## Quick Reference Card

> Summary-only: each subsection is a TL;DR; follow links for full context.

### Core Principles
```text
SSOT + MECE + DRY = Single source, no overlap, no redundancy
SOLID = Single Responsibility, Open/Closed, Liskov Substitution, Interface Segregation, Dependency Inversion
Zero-Overhead = Profile before optimize; avoid abstractions in hot paths
```

### Never Do
- Premature abstraction before the third duplication
- Deep inheritance (> 3 levels)
- God objects (> 10 methods or > 500 LOC)
- Optimize without profiling first

### Always Do
- Composition over inheritance
- Protocol over ABC (95% cases)
- Type hints on public APIs
- Tests before commit (>= 95% coverage)

### Syntax Rules
```python
# Variables/functions: snake_case
user_count = 0
def calculate_total(): ...

# Classes: PascalCase
class UserProfile: ...

# Constants: UPPER_SNAKE_CASE
MAX_RETRY_COUNT = 3

# Strings: single quotes '
message = 'hello'
# F-strings/docstrings: double quotes "
name = f"User {id}"
"""Docstring with double quotes."""
```

### Module Structure
```text
1. Module docstring
2. Imports: stdlib -> third-party -> first-party
3. __all__ for module public API (package roots keep __all__ empty)
4. Types and constants
5. Exceptions and protocols (if any)
6. Public API definitions
7. Private helpers (underscore-prefixed)
```

### File Format
```text
UTF-8 (no BOM), LF only
```

### Docstrings
```text
Public API: Behavior + Args/Returns/Raises + Example
Trivial methods: skip
```

### Compatibility Boundary
```text
Python 3.6-3.13 supported; centralize backports/shims in the compat boundary (Appendix D)
Use typing backports (Appendix D); keep typing.List/Dict/Tuple for 3.6 parsing
Prefer stable import paths; avoid direct backport imports or call-site version checks
Map backend selection goes through the compat boundary; legacy compat paths are banned (Appendix D)
No dataclasses; use the project attrs wrapper; avoid package-root re-exports; TypeVars live in the central registry (Appendix D)
```
Details: [Appendix A](#appendix-a-compatibility-matrix).

### Package & Dependency Policy
```text
Internal di-effect imports require declared pyproject deps (Appendix D)
Optional deps must use project optional-dep helpers + extras (Appendix D)
Extras are MECE; all is the union of extras
Tier boundaries follow the ecosystem plan (Appendix D); update it when internal deps change
```

### Repo Hygiene
```text
All generated output lives under the artifact root (`var/`); no root artifacts
Tool state belongs under the artifact root; tools/ is config-only (Appendix B)
Source and docs remain in existing roots; adding new top-level roots requires SSOT/architecture update
Use project cache-routing hooks (Appendix C)
Artifact path map: Appendix B.
```

### DI & Graph
```text
Markers required: Inject/Param/Value/ConfigKey (unmarked/missing are contract violations in strict mode)
DepKey policy: bare types -> TypeKey; NameKey for config/aliases; no implicit type/name conversion
Cycles are errors unless explicitly broken with Lazy (Lazy only with Inject)
Concurrency: Injector (single) -> ThreadSafeInjector (locked writes) -> AsyncInjector (async gather)
```

### Core Contracts
```text
Result[E, T] only: use Result.success/Result.failure; no Ok/Err aliases
Effect.run / Injector.run return Result; handlers must return Result (use Computation.from_pure for pure values)
Framework failures raise Error; business failures are Result.failure; convert only at boundaries
Core returns data only; logging/metrics via hooks/plugins
```

### CLI Conventions
```text
Use Typer + shared CLI options (Appendix D); no argparse
Config precedence: CLI > env > config file > defaults
Update CLI checks/completions per policy (Appendix D)
```

### Testing & Gates
```text
Canonical commands live in the runbook registry (Appendix D)
Required: policy gate + test gate (IDs in Appendix D)
Opt-in suites are gated by env flags (Appendix C)
Zero-skip rule for default matrix (opt-in suites are deselected, not skipped)
Module size thresholds: prod 500/750; tests 800/1200; scripts/examples 800/1200 (soft/hard)
```

### Threshold Index (Quick Scan)
| Topic | Threshold |
|---|---|
| Module size (prod/tests/scripts+examples) | 500/750, 800/1200, 800/1200 |
| Coverage | line 95%, branch 90%, critical paths 100% |
| Complexity | CCN <=10; inheritance depth <=3 |
| Optimize trigger | >10ms & >100 calls/s OR user latency >100ms |

Details: [Code Standards](#31-code-standards), [Python Idioms](#32-python-idioms), [Quality](#33-quality), [Repo Hygiene](#35-repo-hygiene-artifact-policy), [Docs/SSOT](#36-documentation-ssot), [Package Metadata](#37-package-metadata-dependency-policy), [CLI](#38-cli-conventions-config-precedence), [Structural Patterns](#21-structural-patterns-protocol-abc-composition), [Behavioral Patterns](#22-behavioral-patterns-strategy-observer-adapter), [Dependency Injection](#23-dependency-injection-3-layer-model), [Core Contracts](#26-core-runtime-contracts-result-effect-computation-injector), [Compatibility Matrix](#appendix-a-compatibility-matrix), [Artifact Paths](#appendix-b-artifact-paths), [Operational Flags](#appendix-c-operational-flags-commands), [SSOT Reference Map](#appendix-d-ssot-reference-map), [Project Example Snippets](#appendix-e-project-example-snippets), [Glossary](#appendix-g-glossary)

---

## Layer 1: Decision Lookup (AI Agent Quick Reference)

### 1.1 Decision Matrix (Summary)

Use the full matrix for detailed, project-specific guardrails (Appendix F).

- Prefer simple designs and compose behaviors; abstract on the third duplication.
- Keep contracts explicit: types, Result/Effect, and DI markers at boundaries.
- Use stable import paths and the compat boundary; avoid scattered version checks.
- Optimize only with evidence; preserve testability and observability.

### 1.2 Before Commit Checklist
Run the canonical gates from the runbook registry (Appendix D):
- Policy gate
- Test gate
- Lint/format/coverage gates
- Matrix gate (when multi-version impact)
- Fast-iteration/diff-selection gates (when iterating)

If the runbook is unavailable, use the fallback commands in Appendix C.

**Verify:**
- OK: Policy gate green
- OK: All tests green
- OK: Coverage >= 95% (line), >= 90% (branch)
- OK: Lint/format clean
- OK: Code reduced OR complexity justified

Conditional gates (run when relevant; IDs in Appendix D):
- SSOT docs edits
- Dependencies/pyproject changes
- CLI scripts/options changes
- Diff coverage gating
- Mutation tests (optional)
- Repo hygiene scripts (when artifacts drift)

---

## Layer 2: Implementation Reference

**Note:** Examples are project-flavored and illustrative; names may not match your local modules. See Appendix E for full snippets. For exact import paths or policy IDs, use Appendix D.

### 2.1 Structural Patterns (Protocol, ABC, Composition)

#### Protocol vs ABC (See Section 1.1 for decision criteria)
Principle: prefer Protocol for behavioral contracts; use ABC when you must share implementation.
Example (project-flavored): see Appendix E.1.

#### Composition Over Inheritance (Always prefer at depth > 3)
Principle: use small, focused behaviors and compose them; avoid deep class trees.
Example (project-flavored): see Appendix E.2.

#### Paradigm Selection Matrix
Principle: mutable state -> OOP; pure transformations -> FP.
```text
Has mutable state over time?
|-- YES -> OOP (class with methods)
|   \-- Complex invariants? -> Rich domain object
|       Simple data? -> project attrs wrapper (Appendix D)
\-- NO -> FP (pure functions)
    \-- Data pipeline? -> Comprehensions/generators
        Single operation? -> Utility function
```

### 2.2 Behavioral Patterns (Strategy, Observer, Adapter)

#### Strategy - Multiple algorithms, runtime selection
Principle: push decision to runtime when algorithms vary by input or environment; keep algorithm contracts stable.
Example (project-flavored): see Appendix E.3.

#### Observer - Multiple components react to event
Principle: decouple publishers from subscribers using hooks/events; avoid direct dependencies between listeners.
Example (project-flavored): see Appendix E.4.

#### Adapter - Legacy interface compatibility
Principle: keep legacy surface stable while mapping to modern domain types; isolate translation in one place.
Example (project-flavored): see Appendix E.5.

### 2.3 Dependency Injection (3-Layer Model)
Principle: start with type-level contracts, add hooks for extensibility, then lazy-load optional deps.
Example (project-flavored): see Appendix E.6.

### 2.4 Dependency Markers and Parameter Semantics
Principle: make dependency intent explicit; unmarked params are runtime-only.

Example (project-flavored): see Appendix E.7.

### 2.5 Lazy Dependencies and Cycle Breaks
Principle: cycles are errors unless explicitly broken with `Lazy`.

Example (project-flavored): see Appendix E.8.

### 2.6 Core Runtime Contracts (Result, Effect, Computation, Injector)
Principle: Result and Effect are the core contracts; keep error channels explicit.

Example (project-flavored): see Appendix E.9.

Rules:
- Result type order is `Result[E, T]`; use `Result.success`/`Result.failure` only.
- `Effect.run` and `Injector.run` return Result; handlers must return Result (use `Computation.from_pure` for pure values).
- Framework failures raise `Error` subclasses; business failures are `Result.failure`; convert only at boundaries.
- Core returns data only; logging/metrics via hooks/plugins.

---

## Layer 3: Context & Rationale

### 3.1 Code Standards

#### File Encoding & Line Endings
- **Encoding**: UTF-8 (no BOM)
- **Line endings**: LF only

#### Compatibility Policy (Python 3.6-3.13)
Compatibility is a design constraint, not a patch; keep import paths stable and centralize version handling.

- Use the compatibility layer (Appendix D) and typing backports; avoid direct backport-package imports.
- Prefer capability modules (single import path) over runtime version checks in call sites.
- The authoritative mapping lives in the compatibility boundary ADR (Appendix D).
See Appendix A for the feature/backport matrix.

#### Compatibility Boundary (Project-Specific)
- The compat boundary is the sole import path for backports and runtime shims; avoid direct backport-package imports.
- Use stdlib import paths; the compat boundary provides fallbacks as needed (see Appendix D).
- Legacy compat paths are banned; use capability modules instead (Appendix D).
- Map backend selection must go through the compat boundary; do not hard-code backends (Appendix D).
- Do not import backport packages directly in business logic; route everything through the compat boundary.

#### Imports & Public API
- Import explicit submodules; avoid package-root re-exports (`__all__` stays empty at package roots).
- Core public API additions update the API registry (Appendix D).
- TypeVars are SSOT in the TypeVar registry (Appendix D); never redeclare or re-export them.

#### Naming
- Variables/functions: snake_case
- Classes: PascalCase
- Constants: UPPER_SNAKE_CASE
- Private: leading underscore
- Protocols: Adjective or NounStrategy
Example (project-flavored): see Appendix E.10.

#### Module Structure
- Module docstring: what it does and how to use it.
- Imports order: stdlib -> third-party -> first-party.
- Public API: `__all__` with exported symbols.
- Types and constants first; implementations last.
Example (project-flavored): see Appendix E.11.

#### Module Layout by Context (Enforced)
- Library modules (packages/): docstring -> imports -> `__all__` -> types/constants -> exceptions/protocols -> public API -> private helpers -> module state.
- Tests (tests/): imports -> fixtures/helpers -> tests grouped by behavior; avoid interleaving helpers between tests.
- Scripts/examples (scripts/, examples/): imports -> config -> helpers -> `main()` -> `if __name__ == '__main__':`.

#### Public vs Private Ordering (Enforced)
- Public API comes first; private helpers follow unless a helper is tightly coupled to a single public entrypoint.
- If a private helper is local to one public function/class, place it directly beneath that entrypoint and label it as a helper.
- Keep `__all__` in sync with public definitions; do not export private names.
- Dunder methods stay with their owning class; avoid interleaving unrelated private helpers between public methods.

#### Section Divider Style (Optional, Standardized)
- Use section dividers only for large modules (>300 LOC) to improve scanning.
- If used, prefer this style and Title Case headings:
  - `# ============================================================================`
  - `# Section Name`
- Avoid mixed divider styles in a single file.

#### Logical Block Separation (Enforced)
- Use blank lines to separate conceptual blocks; avoid long, unbroken sections.
- Group related helpers under short comment headers when the file exceeds ~300 LOC.
- Do not mix unrelated concerns in one block; split into helpers or modules instead.

#### Docstring Format
- Describe behavior, args/returns/raises, and include a minimal example.
Example (project-flavored): see Appendix E.12.

#### Formatting & Layout (Enforced)
- Use ruff format (preferred) or black+isort per runbook (Appendix D); do not hand-format around it.
- Imports are single-line groups (stdlib/third-party/first-party) per isort config.
- Two blank lines between top-level defs/classes; one blank line between logical blocks inside functions.
- Function layout: guard clauses first, main logic next, return/side effects last; keep error handling adjacent to the logic it protects.
- Keep line length <= 100; let the formatter enforce it.
- Formatters do not enforce logical ordering; follow the ordering rules above and enforce in review.

#### Type System
- Use TypeVar for generics, ParamSpec to preserve decorator signatures.
- Use @overload for multiple signatures.
- Use Literal for constrained values.
- Use TYPE_CHECKING to avoid runtime import cycles.
Example (project-flavored): see Appendix E.13.

Use `typing.List/Dict/Tuple` for annotations; built-in generics (`list[T]`, `dict[K, V]`) are 3.9+ only.
Avoid `from __future__ import annotations` to preserve Python 3.6 parsing compatibility.

### 3.2 Python Idioms

#### Context Managers (Always for resources, see Quick Ref)
- Always use context managers for resources; avoid manual open/close patterns.
Example (project-flavored): see Appendix E.14.

#### Attrs (Reduce boilerplate)
Project standard: use the project attrs wrapper for data holders (Appendix D); do not use `dataclasses`. Use dict only for internal, ephemeral maps without a public contract.
Example (project-flavored): see Appendix E.15.
`cached_property` relies on `__dict__` on older Python; avoid slots-only classes when using it.

#### EAFP vs LBYL
- EAFP is default (Pythonic); use LBYL only for hot loops.
Example (project-flavored): see Appendix E.16.

#### Caching
- Use compat cache for pure functions with small domains; use LRU for bounded caches.
Example (project-flavored): see Appendix E.17.

#### Memory Optimization
- Use `__slots__` for many instances, generators for large streams, and persistent maps for structural sharing.
Example (project-flavored): see Appendix E.18.

#### MapBackend (Hot Path Maps)
Use MapBackend for hot-path maps; prefer `immutables` when available. Import path details are in Appendix D.
Example (project-flavored): see Appendix E.19.

#### Async Design (I/O-bound only)
- Use async for I/O-bound work; use multiprocessing for CPU-bound work.
Example (project-flavored): see Appendix E.20.

### 3.3 Quality

#### Testing Strategy (Pyramid) (Coverage thresholds in Section 1.1)

| Type | Ratio | Speed | Purpose |
|------|-------|-------|---------|
| Unit | 70% | < 1ms | Functions/classes isolated, no I/O |
| Integration | 20% | < 100ms | Module interactions, real dependencies |
| E2E | 10% | Seconds | Full system, business-critical paths |

#### Testing Pyramid (At a Glance)
```text
        [E2E] 10%
     [Integration] 20%
   [Unit] 70%
```
Ratios are directional targets, not absolute requirements.

#### Coverage Thresholds
- Line: >= 95% (business logic, exclude trivial getters)
- Branch: >= 90% (all if/else paths)
- Critical paths: 100%
- Mutation: >= 80% (tests catch real bugs)

#### Module Size Thresholds (Soft/Hard)
- Production code (packages/): soft 500 lines, hard 750 lines.
- Tests (tests/): soft 800 lines, hard 1200 lines.
- Scripts/examples (scripts/, examples/): soft 800 lines, hard 1200 lines.

Soft threshold: prefer split or justify. Hard threshold: split unless a clear, documented exception.

#### Failure Path Coverage (P1-5)
- Failure scenarios must reach > 80% coverage on critical paths.
- Cover factory exceptions, concurrent failures, and async cancellations (see core testing SSOT).
- Critical paths are a subset of failure paths; apply the stricter requirement where they overlap.

#### Test Layers & Gates
- Unit + integration are default; property/E2E/benchmarks are opt-in.
- Opt-in suites are gated by env flags (Appendix C); avoid importing opt-in deps at module import time.
- Real connector runs require explicit opt-in plus service env vars (Appendix C).
- Legacy tests are opt-in; mark with `@pytest.mark.legacy`.

#### Zero-Skip Rule
Default matrix runs must be green with **zero skips**. Opt-in suites are deselected (not skipped).

#### Observability & Reports
- Tests must emit machine-readable summaries/reports under the test-report path (Appendix B).
- Keep all outputs under the artifact root (see repo hygiene).

#### Diff Coverage
- Generate `coverage.json` via the test gate, then run the diff coverage gate (Appendix D).
- Use the diff-base override env flag when needed (Appendix C).

#### Mutation Testing
Mutation gate is optional and requires `mutmut` (Appendix D).

#### Tests vs Examples
Examples are narrative; tests verify behavior. Never leave a behavior only in examples.

#### Test Hygiene
- Use the shared `build_test_injector()` harness for deterministic overrides.
- If you use the default `di` injector, call `di.reset()` between tests.
- Snapshot updates are opt-in (Appendix C).

#### Documentation Hierarchy

| Level | Format | Required |
|-------|--------|----------|
| Module | `"""What + How to use"""` | Always |
| Class | `"""Responsibility + Architecture"""` | Always |
| Public method | `"""Behavior + Args/Returns/Raises + Example"""` | Always |
| Private method | Inline comment if non-obvious | Optional |
| Skip | `__eq__`, `__hash__`, trivial getters, `@overload` signatures | Not required |

#### Security Note
Never include secrets, credentials, or sensitive data in docstrings. Use environment variables or secure vaults.

#### Performance Profiling
- Use cProfile/pstats for CPU and tracemalloc for memory.
Example (project-flavored): see Appendix E.21.

#### Optimization Gates (must pass BOTH)
- Profiling evidence collected (cProfile/tracemalloc)
- At least one trigger is true:
  - Function > 10ms AND > 100 calls/s (> 1s total impact)
  - OR memory > 100MB AND growing unbounded
  - OR user latency > 100ms (perceptible delay)

### 3.4 Core Principles

#### SSOT (Single Source of Truth)
Each concept has exactly one authoritative definition. All references point to it.

#### MECE (Mutually Exclusive, Collectively Exhaustive)
Complete coverage, no overlap. Every concern has exactly one home.

#### DRY (Don't Repeat Yourself)
Extract and abstract common patterns. Single point of change.

#### SOLID (See Section 2.1-2.3 for implementation patterns)
- **S** - Single Responsibility: One class, one reason to change
- **O** - Open/Closed: Extend via Protocol, don't modify core
- **L** - Liskov Substitution: Subtypes honor base contract
- **I** - Interface Segregation: Small, focused protocols (Readable, Writable)
- **D** - Dependency Inversion: Depend on Protocol, not concrete class

#### Design Values
- **Zero-Overhead**: Profile before optimize (> 10K ops/sec hot paths)
- **First Principles**: Question convention, pursue essence
- **Evolution**: Start simple, refactor on 3rd duplication (Rule of Three)

#### Error Channel & Output Neutrality
- **Error channel**: Business failures use `Result.failure`; framework failures raise `Error` subclasses; convert only at boundaries (ADR-028).
- **Output**: Core returns data only; emit telemetry via hooks/plugins (ADR-011).

---

### 3.5 Repo Hygiene & Artifact Policy
Keep the repo root clean; all generated output goes under the artifact root (Appendix B).
Rationale: keep working trees diff-stable and CI reproducible.
Canonical output map: Appendix B.

**Rules:**
- Never create root artifacts (examples in Appendix B).
- Do not add new top-level roots without updating architecture/SSOT; keep the root stable.
- `tools/` is config-only; runtime state lives under the artifact root (Appendix B).
- Use project cache-routing hooks (Appendix C).
- Use repo hygiene scripts per the runbook registry (Appendix D).

### 3.6 Documentation & SSOT
SSOT documents live under the SSOT root (Appendix D) and are policy-gated.
Rationale: SSOT prevents conflicting guidance and enables automated validation.
**SSOT metadata (required):**
- After H1: **Status**, **Last Updated/Date**, **Reference map** (Appendix D).
- Docs must be registered in DOC_REGISTRY (Appendix D) with Doc IDs.
- Maintain doc counts after edits (Appendix D).
**Style rules:**
- Use ATX headings only; keep heading hierarchy intact.
- Follow Mermaid/table/code conventions in the design style guide (Appendix D).
- Use numeric prefixes once (folder or file, not both); never renumber existing docs.
**Lint rules (SSOT):**
- Follow SSOT lint rules in full; see Appendix D.
Run SSOT checks per the registry (Appendix D).
Docs build output goes to the artifact root (Appendix B); see the docs build gate in Appendix D.

---

### 3.7 Package Metadata & Dependency Policy
Package metadata is SSOT in the Package Metadata Policy (Appendix D).
Rationale: consistent metadata and explicit deps prevent drift and surprise breakages.
**PEP 621 metadata (SSOT):**
- Keep version, `requires-python`, license, readme, authors, and build-system uniform; see policy specifics in Appendix D.
**Dependency rules:**
- Declare direct deps only; transitive deps are not a contract.
- Internal imports (`di_effect_*`) require pyproject deps (dependencies/optional-dependencies); enforce via policy checks (Appendix D).
- Optional deps must use project optional-dep helpers and be declared in extras with minimum versions; see Appendix D for details.
- Extras are MECE; `all` is the union of extras and must be complete and consistent across packages.
- Tier boundaries follow the ecosystem plan (Appendix D); update it when internal deps change.
**Sync & gates:**
- Use dependency/metadata gates and sync helpers per the runbook registry (Appendix D).

---

### 3.8 CLI Conventions & Config Precedence
CLI guidance is SSOT in the CLI Config Precedence doc (Appendix D).
Rationale: stable CLI contracts and precedence reduce environmental surprises.
**Framework & options:**
- Use Typer (shared CLI utilities); argparse is banned (Appendix D).
- Apply shared options and precedence rules defined by the CLI policy (Appendix D).
- Config precedence: CLI options > env vars > config file > defaults.
**Checks & tooling:**
- Run CLI checks per policy (Appendix D).
- Update completions per runbook; use the CLI scaffolding tool when needed (Appendix D).

---

## Layer 4: Advanced Topics

### 4.1 Decision Frameworks

#### Trade-off Hierarchy (High weight wins)

| Factor | Weight | Decision Rule | Hard Constraint |
|--------|--------|---------------|-----------------|
| Simplicity | High | Fewer parts wins | > 3 components = too complex |
| Maintainability | High | Understandable in 6mo wins | > 15 min = refactor |
| Risk | High | Smaller blast radius wins | System-wide failure = no |
| Performance | Medium | Profiled > 100ms wins | User lag = must fix |
| Extensibility | Medium | Supports next 2 features wins | Locked design = debt |

#### Refactoring Priority
(See Section 1.1 for formula: `Priority = (Impact x Frequency) / Cost`)

#### Scoring (1-10)
Impact (cosmetic -> SOLID fix -> architecture), Frequency (< 10/day -> 1K/day), Cost (< 1hr -> 8+hrs)

#### Thresholds
> 15: Immediate | 10-15: Schedule | < 10: Defer

### 4.2 Refactoring Strategies

#### 4-Phase Methodology
1. **Understand**: Characterization tests (> 80%), bug patterns, dependency map
2. **Define**: Check SOLID/DRY/MECE (fix if > 2 violations), match patterns (> 30% complexity reduction)
3. **Implement**: Single principle/commit, tests green, reversible, < 200 lines diff
4. **Validate**: LOC -20% (DRY), CCN < 10, coupling -30% (DI), test speed < 10% slower

#### Rule of Three
1st -> Concrete | 2nd -> Tolerate | 3rd -> **Abstract**

#### Risk
Low (< 1d) -> Tests green | Medium (1-3d) -> Integration tests + review | High (1-2w) -> Feature flags + rollout

#### Refactoring Metrics (Track monthly)

##### Coupling Metrics
- Average dependencies per module: < 3 (excellent)
- Circular dependencies: 0 (mandatory)
- Import chain depth: <= 4

##### Extensibility Metrics
- Protocol count trend (increasing = good)
- Hook coverage (% of key events with hooks)
- Plugin ecosystem health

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

---

## Layer 5: Quality Assurance

### 5.1 Consolidated Self-Check Questions

#### Purpose
Ask at each phase to validate design, architecture, testing, and code quality.

#### Design Phase
- [ ] Can you explain your design in one sentence per component?
- [ ] Would this design accommodate 10x usage increase without major rewrites?
- [ ] Can a new team member understand the core flow in 30 minutes?
- [ ] Have you applied "Rule of Three" before abstracting?
- [ ] Does each abstraction earn its complexity tax?

#### Architecture Maturity
- [ ] Foundation: Can I explain data flow in < 5 min? Everything convention-driven?
- [ ] Robustness: Are changes localized? Clear module boundaries?
- [ ] Scalability: Can new devs contribute in < 1 day? Observability comprehensive?

#### Testing Quality
- [ ] Can tests run in isolation (no shared state)?
- [ ] Do tests fail for the right reason (behavior, not implementation)?
- [ ] Coverage >= 95% on business logic?
- [ ] Are mocks/stubs minimal (testing real behavior)?
- [ ] Can new developers understand test intent in 30 seconds?

#### Code Quality Audit
- [ ] Can a new developer understand this module in 15 minutes?
- [ ] Does each function/class have single, clear responsibility?
- [ ] Can this be tested without external systems?
- [ ] If requirements change, is modification localized?
- [ ] Would this code pass review by Python experts?

#### Refactoring Readiness
- [ ] Have I identified the core essence (what cannot be removed)?
- [ ] Can I list 3+ reasons why current code is complex?
- [ ] Would deleting this make the system simpler without breaking features?

### 5.2 Progressive Enhancement Strategy

#### Architectural maturity stages
1. **Foundation** (Rapid validation)
   - Goal: Validate ideas quickly
   - Approach: Convention over configuration, declarative over imperative
   - Success metric: Data flow explainable in 5 minutes
2. **Robustness** (Managing growth)
   - Goal: Handle increasing complexity gracefully
   - Approach: Domain-driven decomposition, composition over inheritance
   - Success metric: Changes localized to single modules
3. **Scalability** (Long-term sustainability)
   - Goal: Maintain comprehensibility at scale
   - Approach: Observability, immutable infrastructure, versioning
   - Success metric: New developers productive within one day

#### Migration trigger
Move to next stage when current approach creates more friction than value.

## Appendix A: Compatibility Matrix

Project-specific reference for Python 3.6-3.13 support; keep import paths stable.

| Feature | Native | Backport | When |
|---------|--------|----------|------|
| Protocol | 3.8+ | `typing_extensions` | Always import from typing_extensions |
| ParamSpec | 3.10+ | `typing_extensions>=4.0` | Decorator signatures |
| Literal | 3.8+ | `typing_extensions` | Always import from typing_extensions |
| TYPE_CHECKING | 3.5.2+ | Built-in `typing` | Circular imports |
| cache / cached_property | 3.8+ / 3.9+ | Compat cache module (Appendix D) | Always import from compat |
| singledispatchmethod | 3.8+ | Compat dispatch module (Appendix D) | Always import from compat |
| asynccontextmanager | 3.7+ | Compat contextlib module (Appendix D) | Always import from compat |
| nullcontext | 3.7+ | Compat contextlib module (Appendix D) | Always import from compat |
| importlib metadata | 3.8+ | Compat metadata module (Appendix D) | Always import from compat |
| importlib resources | 3.7+ | Compat resources module (Appendix D) | Always import from compat |
| ZoneInfo | 3.9+ | Compat zoneinfo module (Appendix D) | Always import from compat |
| tomllib | 3.11+ | Compat toml module (Appendix D) | Always import from compat |

Key compat entrypoints: see Appendix D.

## Appendix B: Artifact Paths

All generated outputs live under the artifact root (`var/`). This map is project-specific reference.

| Path | Purpose |
| --- | --- |
| `var/artifacts/` | Generated assets (docs, E2E outputs). |
| `var/benchmarks/` | Benchmark storage and baselines. |
| `var/cache/` | Pycache, pytest, Hypothesis, ruff, mypy caches. |
| `var/data/` | Local DBs and snapshots (DuckDB/SQLite). |
| `var/evidence/` | Evidence logs from policy/tests/examples. |
| `var/reports/tests/` | JUnit, coverage.xml, htmlcov, Allure reports. |
| `var/tools/` | External tool runtime state (Airflow/Dagster/etc). |
| `var/tmp/` | Scratch space. |
| `var/venvs/` | Local virtualenvs. |

Root artifact examples (avoid at repo root; keep under `var/`):
- `.pytest_cache`
- `.coverage*`
- `.hypothesis`
- `.benchmarks`
- `.mypy_cache`
- `.ruff_cache`
- `.tox`
- `.venv` / `venv`
- `htmlcov`
- `junit.xml`

Test report outputs (examples):
- RUN-10 emits `summary.json` + `summary.md` under `var/reports/tests/`.
- Allure output defaults to `var/reports/tests/allure-results/` and `var/reports/tests/allure-report/`.
- JUnit and coverage XML default to `var/reports/tests/` unless overridden.

## Appendix C: Operational Flags & Commands

Env flags (opt-in suites and overrides):
- `DI_EFFECT_PROPERTY_TESTS=1` (property tests)
- `DI_EFFECT_LEGACY_TESTS=1` (legacy tests)
- `DI_EFFECT_IT_REAL=1` (real connector runs; requires service env)
- `DI_EFFECT_DIFF_BASE=<ref>` (diff coverage base ref override)
- `DI_EFFECT_SNAPSHOT_UPDATE=1` (snapshot updates)

Cache-routing hooks:
- `sitecustomize.py` routes pycache/Hypothesis/benchmark storage into `var/`.
- `PYTHONPYCACHEPREFIX=var/cache/pycache` should be propagated to tool containers.

Fallback commands (when runbook registry is unavailable):
```bash
python scripts/run/run_policy.py
python scripts/run/run_tests.py
ruff check .  # Python 3.7+
flake8 packages/di-effect-core/src/di_effect_core  # Python 3.6 baseline
black --check packages/di-effect-core/src/di_effect_core
```

---

## Appendix D: SSOT Reference Map

Stable, high-value pointers for policies and registries referenced in this guide.

- SSOT root: `docs/ssot/`
- ADR-032 Compatibility Base Boundary: `docs/ssot/adr/ADR-032-COMPATIBILITY_BASE_BOUNDARY.md`
- Package Metadata Policy: `docs/ssot/guides/reference/07_PACKAGE_METADATA_POLICY.md`
- CLI Config Precedence: `docs/ssot/guides/reference/08_CLI_CONFIG_PRECEDENCE.md`
- Runbook Registry: `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`
- Ecosystem Plan (tier boundaries): `docs/ssot/planning/00/01_ECOSYSTEM_PLAN.md`
- DOC_REGISTRY: `docs/ssot/DOC_REGISTRY.md`
- Design Style Guide: `docs/ssot/guides/design/01_DESIGN_STYLE_GUIDE.md`
- Core public API registry: `packages/di-effect-core/src/di_effect_core/__meta__.py`
- TypeVar registry: `packages/di-effect-core/src/di_effect_core/types.py`

### Key Policy Details (Project-Specific)

**Compatibility boundary specifics:**
- Compat boundary module: `di_effect_compat`.
- Legacy compat path is banned: `di_effect_compat.patches`.
- Map backend selection: `di_effect_compat.map_backend`.
- Project attrs wrapper: `di_effect_compat.attrs.frozen`.
- Key compat entrypoints: `attrs`, `cache`, `contextlib`, `dispatch`, `resources`, `toml`, `zoneinfo`, `metadata`, `constants`, `map_backend`.
- Typing backports: `typing_extensions` (Protocol/Literal/ParamSpec).

**SSOT lint rules (SSOT-07/17/18/25):**
- No CJK in SSOT docs.
- Avoid `<br>`, trailing `\\`, and unseparated thematic breaks.
- Keep heading levels and table columns consistent; escape `\\|` in table cells.
- No BOM; UTF-8 only.

**SSOT metadata checks:**
- SSOT-26 (metadata fields).
- SSOT-03 (DOC_REGISTRY).
- SSOT-09 (doc counts).

**Package metadata specifics:**
- Build system: `hatchling`.
- `requires-python`: `>=3.6,<3.14`.
- Wheel targets: `include = ["/src/<module>"]`, `sources = ["src"]`.

**Dependency import policy:**
- SSOT-16 (internal imports require declared pyproject deps).

**TypeVar registry policy:**
- SSOT-13 (central TypeVar registry).

**Persistent map implementation:**
- `pyrsistent` (structural sharing, used for immutable complex data).

**Optional dependency helpers & updates:**
- Helpers: `optional()` and `require_optional`.
- Requirement updates: RUN-60..63.

**CLI shared options & prefix:**
- `apply_cli_options` includes `--config`, `--config-section`, `--log-json`.
- Env prefix derives from script path (per CLI policy).
- CLI policy: SSOT-10 (Typer required; argparse banned).

**Runbook gate map (Before Commit):**
- Policy gate: RUN-01.
- Tests: RUN-10.
- Fast iteration: RUN-11 (no coverage, maxfail=1).
- Diff selection: RUN-12.
- Matrix: RUN-13 (3.6-3.13).
- Lint: RUN-91 (ruff) or RUN-92 (flake8 for Python 3.6).
- Format: RUN-93 (black --check).
- Coverage: RUN-94.

**Conditional gates & checks:**
- SSOT docs edits: SSOT-01/02/03/09/18/19/25/26 (or RUN-01).
- Dependencies/pyproject: RUN-02..05, RUN-08; internal deps -> SSOT-15/16.
- Dependency sync helpers: RUN-65..67.
- CLI scripts/options: SSOT-10/10A/10D/10E; RUN-37.
- Diff coverage gate: RUN-07 (requires `coverage.json`).
- Mutation gate: RUN-14 (mutmut).
- Repo hygiene: RUN-50/51/52.
- Docs build: RUN-16.

## Appendix E: Project Example Snippets

Project-flavored examples referenced in Layer 2. Use them as guidance; names are illustrative and may differ from local modules. Exact import paths and policy details live in Appendix D.

### E.1 Protocol vs ABC
```python
from abc import ABC, abstractmethod
from typing import Any, List
from typing_extensions import Protocol, runtime_checkable

@runtime_checkable
class Serializable(Protocol):
    def to_dict(self) -> dict: ...

class User:
    def to_dict(self) -> dict:
        return {'name': 'Alice'}

assert isinstance(User(), Serializable)  # OK

class BaseValidator(ABC):
    @abstractmethod
    def validate(self, value: Any) -> bool: ...
    def validate_batch(self, values: List[Any]) -> List[bool]:
        return [self.validate(v) for v in values]
```

### E.2 Composition Over Inheritance
```python
# Bad: 4 levels
class Animal: ...
class Mammal(Animal): ...
class Dog(Mammal): ...
class Retriever(Dog): ...

# Good: Composition
class Retriever:
    def __init__(self) -> None:
        self.locomotion = WalkBehavior()
        self.vocalization = BarkBehavior()
```

### E.3 Strategy Pattern
```python
from typing import Any, List, Type, TypeVar
from typing_extensions import Protocol

T = TypeVar('T')

class CastStrategy(Protocol):
    def can_cast(self, value: Any, target: type) -> bool: ...
    def cast(self, value: Any, target: type) -> Any: ...

def cast(value: Any, target: Type[T], strategies: List[CastStrategy]) -> T:
    for s in strategies:
        if s.can_cast(value, target):
            return s.cast(value, target)
    raise TypeError(f"Cannot cast {type(value)} to {target}")
```

### E.4 Observer Pattern
```python
from typing import Any
from pluggy import HookimplMarker, HookspecMarker

hookspec, hookimpl = HookspecMarker("proj"), HookimplMarker("proj")

class ErrorHooks:
    @hookspec
    def on_error(self, error, phase, context): ...

class MetricsPlugin:
    @hookimpl
    def on_error(self, error: Any, phase: Any, context: Any) -> Any:
        metrics.increment(f"error.{phase}")
```

### E.5 Adapter Pattern
```python
from typing import Any

class LegacyData:
    def get_user_info(self) -> Any:
        return {'userName': 'Alice', 'userAge': 30}

class ModernDataAdapter:
    def __init__(self, legacy: LegacyData) -> None:
        self._legacy = legacy
    def get_user(self) -> User:
        info = self._legacy.get_user_info()
        return User(name=info['userName'], age=info['userAge'])
```

### E.6 DI 3-Layer Model
```python
# Layer 1: Protocol-Based (compile-time type safety)
from typing import Any

class DataProcessor:
    def __init__(self, storage: Serializable) -> None:
        self.storage = storage
    def process(self) -> dict:
        return self.storage.to_dict()

# Layer 2: Hook-Based (runtime extensibility)
from di_effect_core.hooks import hookimpl  # project hook system

class MetricsPlugin:
    @hookimpl
    def on_error(self, error: Any, phase: Any, context: Any) -> Any:
        log_metrics(error)

# Layer 3: Lazy Loading (optional dependencies)
from di_effect_core.optional import optional  # project optional-dep helper

pandas = optional('pandas', '>=1.0')

def process_data(data: Any) -> Any:
    if pandas.available:
        return pandas.DataFrame(data).groupby('key').sum()
    return manual_groupby(data)
```

### E.7 Dependency Markers
```python
from di_effect_core.markers import ConfigKey, Inject, Param, Value  # project markers

class Service:
    def __init__(
        self,
        repo: Inject[Repo],         # DI dependency
        timeout: Param[int],        # runtime-only param
        region: Value[str],         # NameKey from param name
        dsn: ConfigKey[str],        # NameKey with "config." prefix
    ) -> None:
        self.repo = repo
        self.timeout = timeout
        self.region = region
        self.dsn = dsn
```

### E.8 Lazy Cycle Break
```python
from di_effect_core.lazy import Lazy  # project Lazy wrapper
from di_effect_core.markers import Inject

class A:
    def __init__(self, b: Inject[Lazy['B']]) -> None:
        self._b = b

class B:
    def __init__(self, a: Inject[Lazy[A]]) -> None:
        self._a = a
    def use_a(self) -> None:
        a = self._a.get()
        ...
```

### E.9 Core Runtime Contracts
```python
from di_effect_core.computation import Computation  # core abstractions
from di_effect_core.effect import Effect
from di_effect_core.injector import Injector
from di_effect_core.markers import Param
from di_effect_core.result.core import Result

def handler(limit: Param[int]) -> Result[ValueError, int]:
    if limit < 0:
        return Result.failure(ValueError('limit must be >=0'))
    return Result.success(limit)

effect = Effect.pure(1).map(lambda x: x + 1)
result = effect.run({})  # Result[Exception, int]

comp = Computation.from_function(handler)
injector = Injector()
result = injector.run(comp, limit=1)
```

### E.10 Naming Conventions
```python
# Variables/functions: snake_case
from typing import List
user_count: int = 0
def calculate_total(items: List[Decimal]) -> Decimal: ...

# Classes: PascalCase
class UserProfile: ...

# Constants: UPPER_SNAKE_CASE
MAX_RETRY_COUNT: int = 3

# Private: leading underscore
_internal_cache: dict = {}

# Protocols: Adjective or NounStrategy
class Serializable(Protocol): ...
```

### E.11 Module Structure
```python
"""Module docstring: what it does and how to use it."""
# 1. Imports: stdlib -> third-party -> first-party
import sys
from typing_extensions import Protocol
from myproject.core import base
# 2. Public API
__all__ = ['PublicClass', 'public_function']
# 3. Types & Constants
DEFAULT_TIMEOUT: int = 30
# 4. Implementations
class PublicClass: ...
def public_function(): ...
def _private_helper(): ...
```

### E.12 Docstring Format
```python
def calculate_discount(user: User, amount: Decimal) -> Decimal:
    """Calculate discount based on user membership tier.
    Args:
        user: User object with membership info
        amount: Purchase amount before discount
    Returns:
        Discounted amount (Decimal)
    Raises:
        ValueError: If amount is negative
    Example:
        >>> calculate_discount(vip_user, Decimal('100'))
        Decimal('80.00')
    """
    ...
```

### E.13 Type System
```python
from typing import TypeVar, overload, TYPE_CHECKING
from typing_extensions import Literal, ParamSpec, Protocol
# Generic: T = TypeVar('T')
# ParamSpec: Preserves decorator signatures
# @overload: Multiple signatures
# Literal: Restricted values ('lru', 'ttl')
# TYPE_CHECKING: Circular import fix (zero runtime cost)
```

### E.14 Context Managers
```python
# Good: Automatic cleanup
with open('file.txt') as f:
    data = f.read()

# Bad: Leak risk
f = open('file.txt')
data = f.read()
f.close()  # May not execute
```

### E.15 Attrs
```python
from di_effect_compat.attrs import frozen  # import path per Appendix D
@frozen
class Point:
    x: float
    y: float
    def translate(self, dx: float, dy: float) -> 'Point':
        return Point(self.x + dx, self.y + dy)
```

### E.16 EAFP vs LBYL
```python
# EAFP (default, Pythonic)
try:
    return obj.to_dict()
except AttributeError:
    return obj.__dict__

# LBYL (hot loops only, >1K iter/sec)
if hasattr(obj, 'to_dict'):
    return obj.to_dict()
```

### E.17 Caching
```python
from typing import Any
from di_effect_compat.cache import cache  # import path per Appendix D
from functools import lru_cache

# @cache: Pure functions, small domain
@cache
def fibonacci(n: Any) -> Any:
    if n < 2: return n
    return fibonacci(n - 1) + fibonacci(n - 2)

# @lru_cache: Bounded cache, LRU eviction
@lru_cache(maxsize=1000)
def get_user(user_id: int) -> Any:
    return db.query(User).get(user_id)
```

### E.18 Memory Optimization
```python
# __slots__: 40-50% memory for >1K instances
from typing import Any
class Point:
    __slots__ = ('x', 'y')
    def __init__(self, x: float, y: float) -> None:
        self.x = x
        self.y = y

# Generator: O(1) memory for >100K items
def process_stream(data_source: Any) -> Any:
    return (transform(item) for item in data_source if item.is_valid())

# pyrsistent: Structural sharing, 40-60% savings
from pyrsistent import pmap

class Error:
    def __init__(self, message: str, **context: Any) -> None:
        self.context = pmap(context)  # O(log n) updates
```

### E.19 MapBackend
```python
from di_effect_compat.map_backend import map_backend  # import path per Appendix D

state = map_backend()
state = state.set('key', 'value')
```

### E.20 Async Design
```python
# Use async for: Network I/O, File I/O, Database queries
# DON'T use async for: CPU-bound tasks (use multiprocessing)

import asyncio

async def fetch_user(user_id: int) -> User:
    async with httpx.AsyncClient() as client:
        response = await client.get(f"/users/{user_id}")
        return User(**response.json())

# Run: asyncio.run(fetch_user(123))
```

### E.21 Performance Profiling
```python
# CPU: cProfile + pstats
import cProfile, pstats
profiler = cProfile.Profile()
profiler.enable()
expensive_function()
profiler.disable()
pstats.Stats(profiler).sort_stats('cumulative').print_stats(10)

# Memory: tracemalloc
import tracemalloc
tracemalloc.start()
# ... run code ...
snapshot = tracemalloc.take_snapshot()
for stat in snapshot.statistics('lineno')[:10]:
    print(f"{stat.filename}:{stat.lineno} - {stat.size / 1024:.1f} KB")
```

---

## Appendix F: Full Decision Matrix (Reference)

### F.1 Master Decision Matrix
**Usage:** Match your scenario -> Get decision + threshold + implementation reference
**Note:** Matrix entries are project-specific guardrails; follow section links and SSOT docs for authoritative detail.

| Category | Condition | Decision | Threshold | Code Ref |
|----------|-----------|----------|-----------|----------|
| **Abstraction** |  |  |  |  |
| When abstract? | 1st-2nd duplication | Concrete | 3rd use -> abstract | [Section 2.1](#21-structural-patterns-protocol-abc-composition) |
| Protocol or ABC? | Default | Protocol | 95% cases | [Section 2.1](#21-structural-patterns-protocol-abc-composition) |
| Protocol or ABC? | Need shared methods | ABC | Mixin pattern | [Section 2.1](#21-structural-patterns-protocol-abc-composition) |
| Inheritance? | Depth > 3 | Composition | Max 3 levels | [Section 2.1](#21-structural-patterns-protocol-abc-composition) |
| **Paradigm** |  |  |  |  |
| OOP or FP? | Stateful entity | OOP | Mutable state | [Section 2.1](#21-structural-patterns-protocol-abc-composition) |
| OOP or FP? | Transform data | FP | Stateless | [Section 2.1](#21-structural-patterns-protocol-abc-composition) |
| Data holder? | Simple value object (< 5 fields, public/reused) | Project attrs wrapper (Appendix D) | No methods | [Section 3.1](#31-code-standards) |
| **Type System** |  |  |  |  |
| Type hints? | Public API | Always | Contract required | [Section 3.1](#31-code-standards) |
| Type hints? | Private/script | Optional | Internal only | [Section 3.1](#31-code-standards) |
| `List[T]` or built-in generics? | Repo supports 3.6 | `List[T]` | Always (3.6 parser) | [Section 3.1](#31-code-standards) |
| Circular import? | Type hints | `TYPE_CHECKING` | Zero runtime | [Section 3.1](#31-code-standards) |
| TypeVars? | Core types | Central registry (Appendix D) | Always | [Section 3.1](#31-code-standards) |
| Result type order? | Framework API | `Result[E, T]` | Always | [Section 2.6](#26-core-runtime-contracts-result-effect-computation-injector) |
| **Compatibility & Imports** |  |  |  |  |
| Runtime backports? | Stdlib gap | Compat boundary modules (Appendix A) | Always | [Section 3.1](#31-code-standards) |
| Legacy compat path? | Legacy compat path | Avoid; use compat boundary | Always | [Section 3.1](#31-code-standards) |
| Typing backports? | Protocol/Literal/ParamSpec | Typing backports (Appendix D) | Always | [Section 3.1](#31-code-standards) |
| graphlib? | Graph algorithms | stdlib `graphlib` (Appendix A) | Always | [Section 3.1](#31-code-standards) |
| Package root export? | Public API | Avoid; import submodules | Always | [Section 3.1](#31-code-standards) |
| Public API map? | Core public API | Update the API registry (Appendix D) | When adding API | [Section 3.1](#31-code-standards) |
| **Packaging & Dependencies** |  |  |  |  |
| Internal import? | `di_effect_*` cross-package | Declare pyproject dep (dependencies/optional) | Always | [Section 3.7](#37-package-metadata-dependency-policy) |
| Optional dependency? | Extra/optional import | Optional-dep helpers + extras (Appendix D) | Always | [Section 3.7](#37-package-metadata-dependency-policy) |
| Tier boundary? | New internal deps | Update ecosystem plan (Appendix D) | Always | [Section 3.7](#37-package-metadata-dependency-policy) |
| pyproject metadata change? | PEP 621 fields | Metadata gates/sync per policy (Appendix D) | Always | [Section 3.7](#37-package-metadata-dependency-policy) |
| **Performance** |  |  |  |  |
| Optimize? | No data | Don't | Profile first | [Section 3.3](#33-quality) |
| Optimize? | > 100ms + > 100 calls/s | Do optimize | User visible | [Section 3.3](#33-quality) |
| EAFP vs LBYL? | Normal | EAFP | Pythonic | [Section 3.2](#32-python-idioms) |
| EAFP vs LBYL? | Hot loop > 1K iter/s | LBYL | No exception cost | [Section 3.2](#32-python-idioms) |
| List vs Generator? | < 100K + multi-pass | List | Need index/len | [Section 3.2](#32-python-idioms) |
| List vs Generator? | > 100K OR one-pass | Generator | O(1) memory | [Section 3.2](#32-python-idioms) |
| `__slots__`? | < 1K instances | No | Negligible | [Section 3.2](#32-python-idioms) |
| `__slots__`? | > 1K instances | Yes | 40-50% savings | [Section 3.2](#32-python-idioms) |
| Cache? | Pure + small domain | Compat cache decorator (Appendix D) | Unbounded | [Section 3.2](#32-python-idioms) |
| Cache? | Impure or large | `@lru_cache(N)` (`functools.lru_cache`) | Bounded LRU | [Section 3.2](#32-python-idioms) |
| **Quality** |  |  |  |  |
| Class size? | > 10 methods OR > 500 LOC | Split (SRP) | God object | [Section 3.3](#33-quality) |
| Function CCN? | > 10 | Extract subs | Too complex | [Section 3.3](#33-quality) |
| Module size? | Production/tests/scripts+examples | Soft/hard thresholds | 500/750, 800/1200 | [Section 3.3](#33-quality) |
| Coverage? | Line < 95% | Add tests | Business logic | [Section 3.3](#33-quality) |
| Coverage? | Branch < 90% | Edge cases | All paths | [Section 3.3](#33-quality) |
| Failure path coverage? | P1-5 critical | Add tests | > 80% | [Section 3.3](#33-quality) |
| Mutation tests? | Optional | Mutation gate (Appendix D) | Opt-in | [Section 3.3](#33-quality) |
| Doc? | Public API | Always | Behavior+usage | [Section 3.3](#33-quality) |
| Doc? | Trivial | Skip | `__eq__`/getters | [Section 3.3](#33-quality) |
| **Testing & Gates** |  |  |  |  |
| Canonical commands? | Run/test ops | Runbook registry (Appendix D) | Always | [Section 1.2](#12-before-commit-checklist) |
| Policy gate? | Pre-merge | Policy gate (Appendix D) | Always | [Section 1.2](#12-before-commit-checklist) |
| Property tests? | Hypothesis | Env flag (Appendix C) | Opt-in | [Section 3.3](#33-quality) |
| Legacy tests? | Marked legacy | Env flag (Appendix C) | Opt-in | [Section 3.3](#33-quality) |
| Integration/E2E? | Real connectors | Env flag + service env (Appendix C) | Opt-in | [Section 3.3](#33-quality) |
| Matrix skips? | Default matrix | Zero skips | Required | [Section 3.3](#33-quality) |
| Diff coverage? | Changed lines | Diff coverage gate (Appendix D) | When gating diffs | [Section 3.3](#33-quality) |
| **CLI & Tooling** |  |  |  |  |
| CLI framework? | CLI surfaces | Typer + shared CLI options (Appendix D) | Always | [Section 3.8](#38-cli-conventions-config-precedence) |
| Config precedence? | CLI scripts | CLI > env > config > defaults | Always | [Section 3.8](#38-cli-conventions-config-precedence) |
| Completions/checks? | CLI flags changed | CLI checks/completions (Appendix D) | Always | [Section 3.8](#38-cli-conventions-config-precedence) |
| **Anti-Patterns** |  |  |  |  |
| Abstract < 3 uses? | Yes | Inline | Rule of Three | [Section 2.1](#21-structural-patterns-protocol-abc-composition) |
| Depth > 3? | Yes | Composition | Max 3 | [Section 2.1](#21-structural-patterns-protocol-abc-composition) |
| > 20 params? | Yes | Profiles | <= 20 | [Section 3.1](#31-code-standards) |
| Import in class? | Yes | DI via `__init__` | Decouple | [Section 2.3](#23-dependency-injection-3-layer-model) |
| Doc < 90%? | Yes | Add docstrings | >= 90% | [Section 3.3](#33-quality) |
| Optimize w/o data? | Yes | Profile first | Evidence | [Section 3.3](#33-quality) |
| **Refactoring** |  |  |  |  |
| When? | (Impact x Freq)/Cost | > 15: Now, 10-15: Plan, < 10: Skip | ROI | [Section 4.2](#42-refactoring-strategies) |
| Risk? | < 1d isolated | Low | Tests green | [Section 4.2](#42-refactoring-strategies) |
| Risk? | 1-3d module | Medium | +Integration | [Section 4.2](#42-refactoring-strategies) |
| Risk? | 1-2w system | High | +Flags+monitor | [Section 4.2](#42-refactoring-strategies) |
| **DI** |  |  |  |  |
| Type safety? | Yes | Protocol DI | L1 | [Section 2.3](#23-dependency-injection-3-layer-model) |
| Plugins? | Yes | Hook DI | L2 | [Section 2.3](#23-dependency-injection-3-layer-model) |
| Optional? | Yes | Lazy load | L3 | [Section 2.3](#23-dependency-injection-3-layer-model) |
| Param markers? | Constructor params | Inject/Param/Value/ConfigKey | Always | [Section 2.4](#24-dependency-markers-and-parameter-semantics) |
| DepKey? | Type vs name | TypeKey for types; NameKey for config/aliases | Always | [Section 2.4](#24-dependency-markers-and-parameter-semantics) |
| Lazy marker? | Param/Value/ConfigKey | Avoid; Lazy only with Inject | Always | [Section 2.4](#24-dependency-markers-and-parameter-semantics) |
| Cycles? | Strong-edge cycle | Error; break with Lazy | Always | [Section 2.5](#25-lazy-dependencies-and-cycle-breaks) |
| Parallel resolve? | Concurrency needed | AsyncInjector | I/O bound | [Section 2.5](#25-lazy-dependencies-and-cycle-breaks) |
| **Errors** |  |  |  |  |
| Business failure? | Domain validation | Result.failure | Always | [Section 2.6](#26-core-runtime-contracts-result-effect-computation-injector) |
| Framework failure? | DI/config/registry | Error subclass | Always | [Section 2.6](#26-core-runtime-contracts-result-effect-computation-injector) |
| Validation? | Helper/normalize input | ValueError | Explicit | [Section 3.2](#32-python-idioms) |
| Expected fail? | File/network | EAFP | Pythonic | [Section 3.2](#32-python-idioms) |
| Contract? | Type/null wrong | TypeError | Fail fast | [Section 3.1](#31-code-standards) |
| **Data** |  |  |  |  |
| Immutable simple? | Config | Project attrs wrapper (Appendix D) | < 5 fields | [Section 3.2](#32-python-idioms) |
| Immutable complex? | Versions | Persistent map (Appendix D) | 40-60% save | [Section 3.2](#32-python-idioms) |
| Hot-path maps? | Core/runtime | Map backend selection (Appendix D) | MapBackend | [Section 3.2](#32-python-idioms) |
| dict vs class? | Internal + ephemeral (< 3 fields) | dict | Ad-hoc | [Section 3.1](#31-code-standards) |
| dict vs class? | Public/reused OR >= 3 fields | Project attrs wrapper (Appendix D) | Type safe | [Section 3.1](#31-code-standards) |
| **Repo Hygiene** |  |  |  |  |
| Generated output? | Any artifacts | Artifact root only (Appendix B) | Always | [Section 3.5](#35-repo-hygiene-artifact-policy) |
| Tool state? | Runtime data | Artifact root tool state (Appendix B) | Always | [Section 3.5](#35-repo-hygiene-artifact-policy) |
| Root caches? | `.pytest_cache`, `.coverage*` | Never at root | Use cache-routing hooks (Appendix C) | [Section 3.5](#35-repo-hygiene-artifact-policy) |
| **Docs/SSOT** |  |  |  |  |
| SSOT metadata? | SSOT docs | Status + Last Updated + Reference map | Always | [Section 3.6](#36-documentation-ssot) |
| Doc registry? | New SSOT doc | Update DOC_REGISTRY + counts (Appendix D) | Always | [Section 3.6](#36-documentation-ssot) |
| Doc style? | Diagrams/tables | Follow design style guide | Always | [Section 3.6](#36-documentation-ssot) |
| Markdown rules? | SSOT docs | Follow SSOT lint rules (Appendix D) | Always | [Section 3.6](#36-documentation-ssot) |

---

## Appendix G: Glossary

- **ADR**: Architecture Decision Record; a short document capturing a key decision, rationale, and consequences.
- **Artifact root**: The `var/` tree where all generated outputs and tool state must live.
- **Compat boundary**: The single import path for backports and shims; callers should not version-check directly.
- **DI**: Dependency Injection; components declare dependencies and an injector provides them.
- **DRY**: Don't Repeat Yourself; avoid redundant knowledge and duplicated logic.
- **Gate**: A required check or policy that must pass before merge/release.
- **MECE**: Mutually Exclusive, Collectively Exhaustive; categories should not overlap and should fully cover the domain.
- **Runbook**: A canonical, versioned set of commands for repeatable ops and verification.
- **SSOT**: Single Source of Truth; one authoritative place for a fact or policy.
- **TypeVar registry**: The central registry for shared TypeVars to prevent redefinition and drift.


**Document Metadata:**
- **Status:** Active
- **Version:** v11.6 2026-02-12
- **Last Updated:** 2026-02-12
- **Lines:** 1389
- **Architecture:** Scope/Boundary + Quick Reference + 5-layer decision model (Decision Matrix Summary -> Implementation -> Context -> Advanced -> QA) + Appendices (compatibility, artifact paths, operational flags/commands, SSOT reference map + policy details, project example snippets, full decision matrix)
- **Primary Audience:** AI Agents (execution guidance)
- **Secondary Audience:** Human developers (reference)
- **Python Support:** 3.6-3.13 with backports
- **Decision Matrix:** 86 rules x 16 categories
- **Completeness:** Master Matrix + QA checklists cover SOLID/DRY/MECE, compat boundary, DI, testing/gates, repo hygiene, SSOT docs, packaging policy, CLI conventions
