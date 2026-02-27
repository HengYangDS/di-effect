# Development Guidelines

- **Primary Audience:** Engineers (agents and humans)
- **Secondary Audience:** Project stakeholders (reference)

> **Design Philosophy:** "Transform complexity into simplicity through clear contracts, composable
> modules, and evolutionary design."
>
> **Usage Note:** Principle-first guidance; execution protocol lives in `rules/agents/AGENTS.md` and
> `rules/agents/AUTONOMY.md`, while operational scripts and registries live in SSOT references.

## Table of Contents

- [Scope and Boundary](#scope-and-boundary)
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
- [Layer 3: Context and Rationale](#layer-3-context-and-rationale)
  - [3.1 Code Standards](#31-code-standards)
  - [3.2 Python Idioms](#32-python-idioms)
  - [3.3 Quality](#33-quality)
  - [3.4 Core Principles](#34-core-principles)
  - [3.5 Repo Hygiene and Artifact Policy](#35-repo-hygiene-and-artifact-policy)
  - [3.6 Documentation and SSOT](#36-documentation-and-ssot)
  - [3.7 Package Metadata and Dependency Policy](#37-package-metadata-and-dependency-policy)
  - [3.8 CLI Conventions and Config Precedence](#38-cli-conventions-and-config-precedence)
- [Layer 4: Advanced Topics](#layer-4-advanced-topics)
  - [4.1 Decision Frameworks](#41-decision-frameworks)
  - [4.2 Refactoring Strategies](#42-refactoring-strategies)
  - [4.3 API Evolution](#43-api-evolution)
- [Layer 5: Quality Assurance](#layer-5-quality-assurance)
  - [5.1 Consolidated Self-Check Questions](#51-consolidated-self-check-questions)
  - [5.2 Progressive Enhancement Strategy](#52-progressive-enhancement-strategy)
- [Appendices](#appendices)
  - [Appendix A: Compatibility Matrix](#appendix-a-compatibility-matrix)
  - [Appendix B: Artifact Paths](#appendix-b-artifact-paths)
  - [Appendix C: Operational Flags and Commands](#appendix-c-operational-flags-and-commands)
  - [Appendix D: SSOT Reference Map](#appendix-d-ssot-reference-map)
  - [Appendix E: Project Example Snippets](#appendix-e-project-example-snippets)
  - [Appendix F: Full Decision Matrix (Reference)](#appendix-f-full-decision-matrix-reference)
  - [Appendix G: Glossary](#appendix-g-glossary)
- [Document Metadata](#document-metadata)

---

## Scope and Boundary

- **Purpose:** Principle-first guidance for agents and developers in this repo.
- **Focus:** Stable design heuristics, decision frameworks, and project contracts.
- **Placement:** Transient operational detail lives in SSOT or appendices.
- **Conflict rule:** SSOT is authoritative; these guidelines explain how to decide and apply.
- **Reading order:** principles -> quick reference -> decision matrix -> patterns ->
  standards/quality -> advanced -> QA -> appendices.
- **Appendices:** Project-specific tables live in appendices to keep the main flow general.
- **Belongs here:** stable principles, cross-cutting constraints, decision thresholds, and design
  contracts.
- **Belongs in SSOT/runbooks:** volatile commands, full registries, version pins, and
  environment-specific steps.
- **Change rule:** If a rule changes with tooling or ops, move it to SSOT and reference it here.
- **Execution contract:** See `rules/agents/AGENTS.md` and `rules/agents/AUTONOMY.md`; do not
  restate here.

### Rule hierarchy (conflicts):

- Correctness > Safety > Clarity > Consistency > Convenience.
- SSOT > guidelines > local conventions > personal preference.
- Public API stability > internal refactor speed.
- Explicit contracts > implicit behavior; document exceptions in the change summary.

---

## Rules System

- Entry point: `rules/README.md`.
- Agent execution: `rules/agents/AGENTS.md` (entrypoint), `rules/agents/AUTONOMY.md`, and
  `rules/agents/COORDINATION.md`.
- Lint policy: `rules/lint/README.md`.
- Canonical operations: `docs/ssot/` (runbooks and enforcement).

---

## Quick Reference Card

> Summary-only: use this section as a checklist; details live in the layers and appendices.

### Core Principles

```text
SSOT + MECE + DRY = Single source, no overlap, no redundancy
SOLID = Single Responsibility, Open/Closed, Liskov Substitution, Interface Segregation, Dependency Inversion
Evidence-first optimization = Profile before optimize; do not add hot-path abstractions without data
```

### Non-Negotiables

- Keep the repo root clean; all generated output must live under the artifact root (Appendix B).
- No import-time side effects in library modules.
- Explicit exports (`__all__`), no top-level package-root re-exports.
- Compatibility boundary only; no direct backport imports or call-site version checks.
- Rule of Three before abstraction; composition over inheritance.

### Contracts and Compatibility

```text
Python 3.6-3.13 supported; do not use `from __future__ import annotations`
Result[E, T] only; Effect/Injector return Result; handlers return Result
DI markers required: Inject/Param/Value/ConfigKey
```

### Defaults and Gates

- Run the policy + test gates; canonical commands live in the runbook registry (Appendix D).
- Zero-skip rule for the default test matrix; opt-in suites are deselected, not skipped.
- Use diff coverage when gating changes (Appendix D).

### Autonomous Execution (Agents)

- See `rules/agents/AUTONOMY.md` for defaults and
  `docs/ssot/guides/reference/09_AUTONOMOUS_EXECUTION.md` for the SSOT protocol.

### Key Thresholds (Quick Scan)

| Topic                                     | Threshold                                                                                   |
| ----------------------------------------- | ------------------------------------------------------------------------------------------- |
| Module size (prod/tests/scripts+examples) | 500/750, 800/1200, 800/1200                                                                 |
| Module split trigger                      | LOC > soft threshold OR `len(__all__) > 12` OR public classes > 2 OR public functions > 8   |
| Section dividers                          | required when a module has >= 2 content sections (excluding imports); line count irrelevant |
| Class group headers                       | class >200 LOC                                                                              |
| Coverage                                  | line 95%, branch 90%, critical paths 100%                                                   |
| Complexity                                | CCN \<=10; inheritance depth \<=3                                                           |
| Optimize trigger                          | >10ms & >100 calls/s OR user latency >100ms OR memory >100MB & growing unbounded            |

Details: see Sections 3.1-3.3 and the appendices.

---

## Layer 1: Decision Lookup (AI Agent Quick Reference)

### 1.1 Decision Matrix (Summary)

Use the full matrix for detailed, project-specific guardrails (Appendix F).

- Default to the simplest design; compose behaviors; abstract on the third duplication.
- Keep contracts explicit: types, Result/Effect, and DI markers at boundaries.
- Use stable import paths and the compat boundary; do not add call-site version checks.
- Optimize only with evidence; preserve testability and observability.

### 1.2 Before Commit Checklist

Run the canonical gates from the runbook registry (Appendix D):

- Policy gate
- Test gate
- Lint/format/coverage gates
- Matrix gate (when multi-version impact)
- Fast-iteration/diff-selection gates (when iterating)

If the runbook is unavailable, use the fallback commands in Appendix C.

#### Verify:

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
- Mutation tests (opt-in)
- Repo hygiene scripts (when artifacts drift)

#### Commit Cadence (ACP-2)

Use the ACP-2 git automation to keep commits small, isolated, and traceable:

- One task per commit; do not mix multiple task scopes.
- Keep commits small; respect `.config/tooling/agents/git.toml` limits and split if exceeded.
- Do not commit when the task is blocked or unclaimed.
- Avoid staged leftovers; keep the index clean before commit.
- Prefer `branch_strategy=agent` or `branch_strategy=task` for multi-agent safety.
- Run policy/test gates before merge or release; commit automation is not a substitute.

---

## Layer 2: Implementation Reference

**Note:** Examples are illustrative only. Do not copy import paths or IDs from them. Use Appendix D
for authoritative paths and policy IDs.

### 2.1 Structural Patterns (Protocol, ABC, Composition)

#### Protocol vs ABC (See Section 1.1 for decision criteria)

Rule: use Protocol for behavioral contracts; use ABC only when sharing implementation. Example
(project-flavored): see Appendix E.1.

#### Composition Over Inheritance (Required when inheritance depth > 3)

Rule: inheritance depth > 3 is not allowed; refactor to composition with behaviors that stay within
class size thresholds (Section 3.3). Example (project-flavored): see Appendix E.2.

#### Paradigm Selection Matrix

Rule: use classes when state mutates across calls; use pure functions when inputs fully determine
outputs.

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

Rule: use Strategy when multiple algorithms are selected at runtime; keep a stable algorithm
protocol. Example (project-flavored): see Appendix E.3.

#### Observer - Multiple components react to event

Rule: decouple publishers from subscribers using hooks/events; listeners must not depend on each
other. Example (project-flavored): see Appendix E.4.

#### Adapter - Legacy interface compatibility

Rule: keep the legacy surface stable while mapping to modern domain types; isolate translation in
one adapter. Example (project-flavored): see Appendix E.5.

### 2.3 Dependency Injection (3-Layer Model)

Rule: start with type-level contracts, add hooks for extensibility, then lazy-load optional deps.
Example (project-flavored): see Appendix E.6.

### 2.4 Dependency Markers and Parameter Semantics

Rule: mark every dependency parameter with Inject/Param/Value/ConfigKey; unmarked params are
runtime-only.

Example (project-flavored): see Appendix E.7.

### 2.5 Lazy Dependencies and Cycle Breaks

Rule: cycles are errors unless explicitly broken with `Lazy`.

Example (project-flavored): see Appendix E.8.

### 2.6 Core Runtime Contracts (Result, Effect, Computation, Injector)

Rule: Result and Effect are the core contracts; keep error channels explicit.

Example (project-flavored): see Appendix E.9.

Rules:

- Result type order is `Result[E, T]`; use `Result.success`/`Result.failure` only.
- `Effect.run` and `Injector.run` return Result; handlers must return Result (use
  `Computation.from_pure` for pure values).
- Framework failures raise `Error` subclasses; business failures are `Result.failure`; convert only
  at boundaries.
- Core returns data only; logging/metrics via hooks/plugins.

---

## Layer 3: Context and Rationale

### 3.1 Code Standards

#### File Encoding and Line Endings

- **Encoding**: UTF-8 (no BOM)
- **Line endings**: LF only
- When writing text files in Python, open with `newline='\n'`; do not rely on platform defaults.

#### Compatibility Policy (Python 3.6-3.13)

Compatibility is a design constraint, not a patch; keep import paths stable and centralize version
handling.

- Use the compatibility layer (Appendix D) and typing backports; do not import backport packages
  directly.
- Use capability modules (single import path); do not add runtime version checks in call sites.
- The authoritative mapping lives in the compatibility boundary ADR (Appendix D). See Appendix A for
  the feature/backport matrix.

#### Compatibility Boundary (Project-Specific)

- The compat boundary is the sole import path for backports and runtime shims; do not import
  backport packages directly.
- Use stdlib import paths; the compat boundary provides fallbacks as needed (see Appendix D).
- Compat shims preserve public names; avoid private alias re-exports or underscore renames unless an
  ADR/API change requires it.
- Required dependencies must fail fast when missing; fallbacks are only for optional extras (see
  ADR-032/ADR-029).
- Legacy compat paths are banned; use capability modules instead (Appendix D).
- Map backend selection must go through the compat boundary; do not hard-code backends (Appendix D).
- Do not import backport packages directly in business logic; route everything through the compat
  boundary.

#### ADR Alignment (Enforced)

- For boundary changes (core, compat, policy, metadata), identify the governing ADR/SSOT entry
  before editing.
- If an ADR exists, follow it; if change conflicts, update the ADR first or request explicit
  confirmation.
- Avoid speculative refactors; changes must tie to a bug, failing test, or explicit request.

#### Imports and Public API

- Import explicit submodules; do not use top-level package-root re-exports (`__all__` stays empty at
  top-level roots). Subpackage facades are allowed when splitting.
- `__all__` is an **exports** declaration (the surface), not the Public API implementation block.
- `__all__` stays unannotated (no type hints or type comments); keep a plain list literal or empty
  list.
- Core public API additions update the API registry (Appendix D).
- TypeVars are SSOT in the TypeVar registry (Appendix D); never redeclare or re-export them.

#### Naming

- Variables/functions: snake_case
- Classes: PascalCase
- Constants: UPPER_SNAKE_CASE
- Private: leading underscore
- Protocols: Adjective or NounStrategy Example (project-flavored): see Appendix E.10.

#### Module Structure

- Module docstring: what it does and how to use it (see Docstring Format for the module template).
- Imports order: stdlib -> third-party -> first-party.
- Exports: `__all__` lists exported symbols; top-level package roots keep `__all__` empty; private
  modules may set `__all__ = []`.
- Types and constants first; implementations last. Example (project-flavored): see Appendix E.11.

#### Module Layout by Context (Enforced)

- Module docstring first line states a single responsibility; if it cannot, split per the Module
  Split Strategy.
- Library modules (packages/): docstring -> imports (if any) -> dependency guard (optional) ->
  **exports** (`__all__`, if any) -> types/constants -> exceptions/protocols -> public API (public
  defs) -> private helpers -> module state.
- Dependency guard = optional/backport import selection or runtime dependency gating; keep it free
  of business logic.
- If all imports are conditional, keep them inside the dependency guard and omit a separate Imports
  section.
- Optional `Type Checking` section (for `if TYPE_CHECKING`) comes immediately after Imports and
  before dependency guard/local imports.
- Tests (tests/): imports -> fixtures/helpers -> tests grouped by behavior; do not interleave
  helpers between tests.
- Scripts/examples (scripts/, examples/): imports -> type checking (optional) -> local imports (if
  any) -> exports (if any) -> config -> CLI -> public API (examples only, when teaching) -> helpers
  -> `main()` -> `if __name__ == '__main__':` -> definitions (optional) -> module state. If a
  `__main__` block exists, a `main()` function is required, and both must live in the Main section.
- In scripts that use Typer, define `app = typer.Typer(...)` and CLI option/argument constants in
  the CLI section, never in Imports or Config.
- In Typer scripts, place `@app.command`/`@app.callback` functions in the CLI section; keep helper
  functions in Helpers, and keep Main limited to `main()` plus the `if __name__` block below.
- Script helper visibility: scripts/tools allow public only for CLI command/callbacks and `main()`;
  all other helpers must be private (prefix `_`). Examples may expose public helpers only when they
  are the teaching API or referenced externally; otherwise keep helpers private. Shared helpers must
  live under `scripts/_shared` with explicit exports, and public helpers belong in a Public API
  section (not Helpers).
- Scripts/examples may include a `Definitions` section (for exported DAGs/graphs) immediately before
  Module State; keep it limited to assembling exported definitions.
- Keep module state in one contiguous block at the end; do not interleave caches/config with public
  APIs.
- Import-time side effects (I/O, network, filesystem, env mutation) are banned in library modules;
  keep them in functions. **Exception:** orchestration definition modules (for example,
  `tools/**/flows` and `tools/airflow/dags`) may construct DAGs/Definitions at import time but must
  remain deterministic and side-effect-light (no I/O/network; `sys.path` bootstrap only if
  required).
- Scripts include a bootstrap block only when they must set `sys.path` or call
  `configure_pycache_prefix`; otherwise omit it. Prefer shared bootstrap helpers; invoke from
  `main()`/CLI or definition builders, and keep the block \<= 10 lines with no other logic or
  imports.
- Omit any section that has no content; never create empty divider sections.
- Section ordering is schema-driven; update `rules/lint/module_layout.schema.json` when introducing
  new section headers.

#### Public vs Private Ordering (Enforced)

- Applies to library modules (packages/). Scripts/tests/examples follow their context layout.
- Public = top-level symbol without a leading underscore that is intended for import/use outside the
  module. Private = leading underscore or nested helper that is not part of the API surface.
- Public API comes first; private helpers follow. Helpers sections must be private-only; public
  functions/classes may not live under Helpers.
- If a helper is used by exactly one public entrypoint, nest it inside that entrypoint; otherwise
  keep helpers in the private section.
- Keep `__all__` in sync with public definitions; do not export private names.
- Dunder methods stay with their owning class; do not interleave unrelated private helpers between
  public methods.
- Scripts/tools: only CLI command/callbacks and `main()` are public; all other helpers are private.
  Examples: default to private helpers; public helpers are allowed only when they are part of the
  teaching API and must include a docstring that explains intended use.

#### Class Layout (Enforced)

- Class docstring -> class constants/type aliases -> `__slots__` / attrs fields ->
  `__init__`/`__attrs_post_init__`.
- Public properties and methods next, ordered by usage flow (build -> configure -> execute ->
  serialize/cleanup).
- Keep property getter/setter together; keep dunder methods with the public API they implement.
- Private helpers last; if a helper serves one public method, keep it adjacent and label it.
- For classes >200 LOC, add one-line comment headers in Title Case to separate groups (no divider
  lines).

#### Consistency Rule (Non-Negotiable)

- Any file you touch must be brought into compliance with the layout and ordering rules above.
- If compliance would expand scope, document the exception explicitly in the PR summary.
- Verify layout compliance with RUN-95 (Appendix D).
- The layout check enforces docstring/import ordering, **all** placement, public-before-private,
  module-state-at-end, no import-time expressions, and divider rules.
- Scope guard: "touch" means an intentional content change. Do not introduce format-only edits or
  repo-wide layout normalization without explicit instruction.
- If layout compliance would touch many files or primarily reorders blocks, stop and request a
  narrower scope before proceeding.

#### Style Cohesion (Beyond Linters)

- Linters/formatters enforce syntax; they do not enforce narrative flow or logical grouping.
- Apply module/class layout rules and divider standards consistently across files.
- When styles conflict, normalize to the project standard; do not mix conventions within a file.

#### Section Divider Style (Enforced When Required)

- Use standardized dividers when they improve scanning.
- Dividers required when a module has >= 2 content sections (excluding imports); line count
  irrelevant.
- Do not add empty sections; if there are no imports, omit the Imports divider entirely.
- Docstring-only modules do not require dividers.
- For small modules, keep the number of sections minimal to avoid visual noise; when there are two
  sections, dividers are still required.
- Use this style and Title Case headings:
  - `# ============================================================================`
  - `# Section Name`
  - `# ============================================================================`
- Surround each divider block with a single blank line above and below, except at file start/end.
- If a divider is adjacent to a top-level `def`/`class` (nearest top-level neighbor), enforce the
  PEP8 two-blank-line rule between them; the two-blank-line rule overrides the single-blank-line
  divider rule.
- Do not place a divider between consecutive top-level `def`/`class` blocks; dividers only separate
  sections (Imports/Exports/etc).
- Section names must be unique within a module; do not repeat a section header.
- Do not mix divider styles in a single file.
- When you introduce dividers in a file, normalize the entire file to the same divider style.
- Do not add dividers as a standalone change across the repo; limit divider normalization to the
  files you are already editing or that are explicitly in scope.

#### Logical Block Separation (Enforced)

- A logical block is a contiguous section of related statements or definitions (section or
  sub-block). Do not mix public and private items in the same block.
- Separate each logical block with a blank line; no block exceeds 40 lines without a blank line or a
  one-line header.
- When a file grows beyond the soft threshold, group related helpers under one-line comment headers
  in Title Case (no divider lines).
- Do not mix unrelated concerns in one block; split into helpers or modules instead.
- Order blocks by usage flow (top-to-bottom narrative), not alphabetical order.

#### Docstring Format

- **Scope**: Required for module-level public functions/classes in `packages/`. Methods only need
  docstrings when behavior is non-obvious or they represent an external contract.
- **Style**: Google docstring format (Summary + sections). Use Google section labels and keep
  sections minimal and relevant.
- **Public API rule**: Public APIs default to the standard multi-line docstring. A one-line
  docstring is allowed only when **all** of the following are true:
  - Behavior is self-explanatory from name/signature and adds no extra contract.
  - Pure/passthrough logic (no IO, no mutation of external state).
  - No optional behavior flags or branching semantics.
  - \<= 2 parameters and no implicit global state.
  - No documented exceptions beyond obvious built-ins.
  - Return value is obvious from name/signature. Private helpers should use a one-line summary
    unless the behavior is fully self-explanatory from the name/signature.
- **Standard template** (sections in order; omit only when truly not applicable):
  - Summary line (single sentence stating **purpose** and **what**).
  - Blank line.
  - `Args:` list each parameter with intent (not merely type).
  - `Returns:` describe the returned value and shape (omit if None).
  - `Raises:` document explicit exceptions raised.
  - `Examples:` 1–3 lines; keep examples minimal and realistic.
  - `Notes:` optional; capture design rationale, constraints, or non-obvious trade-offs.
- **Content rules (DRY/MECE)**:
  - Do not restate types or parameter names already obvious from the signature.
  - Do not rephrase implementation steps; explain intent, contracts, and edge cases.
  - Focus on “why this exists” and “what guarantee it provides,” not “how it is implemented.”
- **Precision**: Avoid repeating the symbol name; explain what is non-obvious.
- **Comments**: Use comments only for non-obvious implementation details; do not restate docstrings.
- Module docstring template (enforced for packages/):
  - Line 1: single-responsibility summary.
  - Then 2-3 labeled lines in this order, one sentence each:
    - `Responsibility:` what the module owns and **why** it exists (include a rationale clause).
    - `Usage:` how callers use the module (high-level, not API enumeration).
    - `Boundary:` what is out of scope or intentionally not handled.
  - Keep module docstrings 4-6 lines total; move detailed lists to SSOT docs.
  - Avoid repeating public class/function names unless needed to disambiguate. Example
    (project-flavored): see Appendix E.12.

#### Formatting and Layout (Enforced)

- Use ruff format for code formatting; do not run black/flake8. Do not hand-format around it.
- Imports are single-line groups (stdlib/third-party/first-party) per ruff isort rules.
- Two blank lines between top-level defs/classes; one blank line between logical blocks inside
  functions.
- Function layout: guard/validate -> normalize -> core logic -> side effects -> return. Keep error
  handling adjacent to the logic it protects.
- Keep line length \<= 100; let the formatter enforce it.

#### Exception Handling (Enforced)

- Avoid `except Exception` or bare `except`; capture explicit exception types.
- Use `DEFAULT_SAFE_EXCEPTIONS` for safe wrappers (Result/IO/batch/saga/reactive) instead of broad
  catches.
- Optional dependency imports should catch `ImportError` (and `DependencyError` from optional
  helpers).
- Adapter/plugin interface checks raise `AttributeError` when required attributes/methods are
  missing or non-callable; reserve `TypeError` for invalid argument types/values.
- Use `di_effect_core.optional.core.require_callable` for adapter/plugin callability checks to
  centralize AttributeError semantics.
- Adapter/plugin boundaries may catch `Exception` only to normalize third-party error taxonomies;
  keep scope narrow, document the boundary, and use a named tuple constant (e.g.,
  `_VALIDATOR_FALLBACK_EXCEPTIONS`).

#### Formatting Scope Guardrails (Enforced)

- Never run formatters on the repo root. Always pass explicit paths or a changed-only file list.
- If a formatter would touch files outside the current task scope, stop and narrow the target list
  first.
- Treat any mass formatting as a scope expansion that requires explicit instruction and a clear file
  list.

#### Type System

- Use TypeVar for generics, ParamSpec to preserve decorator signatures.
- Use @overload for multiple signatures.
- Use Literal for constrained values.
- Use TYPE_CHECKING to prevent runtime import cycles. Example (project-flavored): see Appendix E.13.

Use `typing.List/Dict/Tuple` for annotations; built-in generics (`list[T]`, `dict[K, V]`) are 3.9+
only. Do not use `from __future__ import annotations` to preserve Python 3.6 parsing compatibility.

### 3.2 Python Idioms

#### Context Managers (Always for resources, see Quick Ref)

- Always use context managers for resources; do not manually open/close. Example (project-flavored):
  see Appendix E.14.

#### Attrs (Reduce boilerplate)

Project standard: use the project attrs wrapper for data holders (Appendix D); do not use
`dataclasses`. Use dict only for internal, ephemeral maps without a public contract. Example
(project-flavored): see Appendix E.15. `cached_property` relies on `__dict__` on older Python; do
not use slots-only classes with it.

#### EAFP vs LBYL

- EAFP is default; use LBYL only for loops > 1K iterations/sec or when called inside an
  optimization-trigger function. Example (project-flavored): see Appendix E.16.

#### Caching

- Use compat cache for pure functions with bounded domains (\<= 1K distinct keys).
- Use `functools.lru_cache(maxsize=N)` for larger but still bounded domains. Example
  (project-flavored): see Appendix E.17.

#### Memory Optimization

- Use `__slots__` when expected instances > 1K.
- Use generators for streams > 100K items or one-pass processing.
- Use persistent maps when you require structural sharing across versions. Example
  (project-flavored): see Appendix E.18.

#### MapBackend (Hot Path Maps)

Use MapBackend for maps used in functions that meet the optimization trigger or are on critical
paths; select the `immutables` backend when installed, otherwise fall back per the compat policy
(Appendix D). Example (project-flavored): see Appendix E.19.

#### Async Design (I/O-bound only)

- Use async for I/O-bound work; use multiprocessing for CPU-bound work. Example (project-flavored):
  see Appendix E.20.

### 3.3 Quality

#### Testing Strategy (Pyramid)

| Type        | Ratio | Speed   | Purpose                                |
| ----------- | ----- | ------- | -------------------------------------- |
| Unit        | 70%   | < 1ms   | Functions/classes isolated, no I/O     |
| Integration | 20%   | < 100ms | Module interactions, real dependencies |
| E2E         | 10%   | Seconds | Full system, business-critical paths   |

Ratios are directional targets, not absolute requirements.

#### Coverage Thresholds

- Line: >= 95% (business logic, exclude accessors with no logic)
- Branch: >= 90% (all if/else paths)
- Critical paths: 100%
- Mutation: >= 80% (tests catch real bugs)

#### Module Size Thresholds (Soft/Hard)

- Production code (packages/): soft 500 lines, hard 750 lines.
- Tests (tests/): soft 800 lines, hard 1200 lines.
- Scripts/examples (scripts/, examples/): soft 800 lines, hard 1200 lines.

Soft threshold: split required per the Module Split Strategy if you touch the file. Hard threshold:
split in the same PR, no exception.

#### Module Split Strategy (Cohesion-First)

**First principles:** maximize cohesion, minimize coupling, keep import graphs acyclic, and make the
public surface explicit. Suffix variants are not used.

Split triggers (any true => split required in the same PR if you touch the file):

- LOC exceeds the soft threshold for its category.
- `len(__all__) > 12`.
- Public classes in `__all__` > 2.
- Public functions in `__all__` > 8.

Hard trigger (same PR, no exception):

- LOC exceeds the hard threshold.

Placement rules (deterministic):

- Use same-package modules when ALL are true:
  - Split yields \<= 3 modules.
  - All modules are public (module name does not start with `_` and each module defines a non-empty
    `__all__`).
  - No shared private helpers/types are needed (used by >= 2 modules and not listed in `__all__`).
  - Import graph is acyclic with max depth 1 (no module imports another module that imports a
    third).
- Use a subpackage when ANY are true:
  - Split yields 4+ modules.
  - Any shared private helpers/types are needed (used by >= 2 modules and not listed in `__all__`).
  - Any internal-only modules are needed (name starts with `_` or `__all__` is empty).
  - Import graph would be bidirectional or cyclic.

Execution rules:

- Same-package split: delete the original file and create responsibility-named modules in the same
  directory (no `<module>_<variant>`). Update imports and `__all__` to reflect the new public
  surface.
- Subpackage split: replace the file with `<module>/__init__.py` (minimal = package docstring +
  imports + `__all__` listing submodules intended for external import, or `__all__ = []` when none;
  no symbol re-exports unless SSOT-approved) and add responsibility-named modules inside.
- Mirror tests under `tests/.../<module>/` with `test_<part>.py` files.
- Keep shared types in `types.py`; keep shared helpers in `_shared.py`.

Naming rules:

- Use responsibility nouns (`registry.py`, `policy.py`, `io.py`, `models.py`, `types.py`,
  `_shared.py`). No suffix variants.

#### Failure Path Coverage (P1-5)

- Failure scenarios must reach > 80% coverage on critical paths.
- Cover factory exceptions, concurrent failures, and async cancellations (see core testing SSOT).
- Critical paths are a subset of failure paths; apply the stricter requirement where they overlap.

#### Test Layers and Gates

- Unit + integration are default; property/E2E are opt-in.
- Opt-in suites are gated by env flags (Appendix C); do not import opt-in deps at module import time
  (import inside the test/fixture).
- Real connector runs require explicit opt-in plus service env vars (Appendix C).
- Legacy tests are opt-in; mark with `@pytest.mark.legacy`.

#### Zero-Skip Rule

Default matrix runs must be green with **zero skips**. Opt-in suites are deselected (not skipped).

#### Observability and Reports

- Tests must emit machine-readable summaries/reports under the test-report path (Appendix B).
- Keep all outputs under the artifact root (see repo hygiene).

#### Diff Coverage

- Generate `coverage.json` via the test gate, then run the diff coverage gate (Appendix D).
- Use the diff-base override env flag when needed (Appendix C).

#### Mutation Testing

Mutation gate is opt-in and requires `mutmut` (Appendix D).

#### Tests vs Examples

Examples are narrative; tests verify behavior. Never leave a behavior only in examples.

#### Test Hygiene

- Use the shared `build_test_injector()` harness for deterministic overrides.
- If you use the default `di` injector, call `di.reset()` between tests.
- Snapshot updates are opt-in (Appendix C).

#### Documentation Hierarchy

| Level          | Format                                                                | Required     |
| -------------- | --------------------------------------------------------------------- | ------------ |
| Module         | `"""What + How to use"""`                                             | Always       |
| Class          | `"""Responsibility + Architecture"""`                                 | Always       |
| Public method  | `"""Behavior + Args/Returns/Raises + Example"""`                      | Always       |
| Private method | One-line docstring unless fully self-explanatory                      | Optional     |
| Skip           | `__eq__`, `__hash__`, accessors with no logic, `@overload` signatures | Not required |

#### Security Note

Never include secrets, credentials, or sensitive data in docstrings. Use environment variables or
secure vaults.

#### Performance Profiling

- Use cProfile/pstats for CPU and tracemalloc for memory. Example (project-flavored): see Appendix
  E.21.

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

- **Evidence-First Optimization**: Profile before optimize; only change hot paths with data
- **First Principles**: Question convention, pursue essence
- **Evolution**: Start simple, refactor on 3rd duplication (Rule of Three)

#### Error Channel and Output Neutrality

- **Error channel**: Business failures use `Result.failure`; framework failures raise `Error`
  subclasses; convert only at boundaries (ADR-028).
- **Output**: Core returns data only; emit telemetry via hooks/plugins (ADR-011).

### 3.5 Repo Hygiene and Artifact Policy

Keep the repo root clean; all generated output goes under the artifact root (Appendix B). Rationale:
keep working trees diff-stable and CI reproducible. Canonical output map: Appendix B.

#### Rules:

- Never create root artifacts (examples in Appendix B).
- Do not add new top-level roots without updating architecture/SSOT; keep the root stable.
- `tools/` is config-only; runtime state lives under the artifact root (Appendix B).
- Use project cache-routing hooks (Appendix C).
- Use repo hygiene scripts per the runbook registry (Appendix D).

### 3.6 Documentation and SSOT

SSOT documents live under the SSOT root (Appendix D) and are policy-gated. Rationale: SSOT prevents
conflicting guidance and enables automated validation. **SSOT metadata (required):**

- After H1: **Status**, **Last Updated/Date**, **Reference map** (Appendix D).
- Docs must be registered in REGISTRY (Appendix D) with Doc IDs.
- Maintain doc counts after edits (Appendix D). **Style rules:**
- Use ATX headings only; keep heading hierarchy intact.
- Use `---` only between H2 sections (and to close front matter); do not use between H3/H4 sections.
- Follow Mermaid/table/code conventions in the design style guide (Appendix D).
- Use numeric prefixes once (folder or file, not both); never renumber existing docs. **Lint rules
  (SSOT):**
- Follow SSOT lint rules in full; see Appendix D. Run SSOT checks per the registry (Appendix D).
  Docs build output goes to the artifact root (Appendix B); see the docs build gate in Appendix D.

### 3.7 Package Metadata and Dependency Policy

Package metadata is SSOT in the Package Metadata Policy (Appendix D). Rationale: consistent metadata
and explicit deps prevent drift and surprise breakages. **PEP 621 metadata (SSOT):**

- Keep version, `requires-python`, license, readme, authors, and build-system uniform; see policy
  specifics in Appendix D. **pyproject layout (SSOT):**
- Section order, dependency grouping, and extras ordering must follow the Package Metadata Policy
  (Appendix D).
- Never hand-reorder pyproject sections or dependency groups; use the layout generator/check in
  Appendix D.
- Compatibility packages group dependencies by capability (foundation, immutables, async/context,
  decorators/dispatch, importlib metadata/resources, graph/timezone, TOML) rather than Python
  version order.
- For conditional variants of the same dependency, list the legacy (smaller Python) constraint first
  and the modern constraint second; keep variants adjacent.
- Version ranges always use ascending bounds (`>=min,<max`) for both `requires-python` and
  dependency specifiers. **Dependency rules:**
- Declare direct deps only; transitive deps are not a contract.
- Internal imports (`di_effect_*`) require pyproject deps (dependencies/optional-dependencies);
  enforce via policy checks (Appendix D).
- Dependency marker sets must be consistent across packages; do not mix marker variants for the same
  dependency.
- Within a package, a dependency must use the same marker set across dependency groups (dependencies
  vs extras).
- Optional deps must use project optional-dep helpers and be declared in extras with minimum
  versions; see Appendix D for details.
- Optional dependency handles created via `optional()` are private module state; prefix with `_` and
  do not export.
- Extras are MECE; `all` is the union of extras and must be complete and consistent across packages.
- `all` is derived from extras; list only `{package}[extra]` entries and never raw dependencies.
- `all` must list extras in the same order they appear in `project.optional-dependencies`.
- Tier boundaries follow the ecosystem plan (Appendix D); update it when internal deps change.

#### Sync & gates:

- Use dependency/metadata gates and sync helpers per the runbook registry (Appendix D).

### 3.8 CLI Conventions and Config Precedence

CLI guidance is SSOT in the CLI Config Precedence doc (Appendix D). Rationale: stable CLI contracts
and precedence reduce environmental surprises. **Framework & options:**

- Use Typer (shared CLI utilities); argparse is banned (Appendix D).
- Apply shared options and precedence rules defined by the CLI policy (Appendix D).
- Config precedence: CLI options > env vars > config file > defaults. **Checks & tooling:**
- Run CLI checks per policy (Appendix D).
- Update completions per runbook; use the CLI scaffolding tool when needed (Appendix D).

---

## Layer 4: Advanced Topics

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

---

## Layer 5: Quality Assurance

### 5.1 Consolidated Self-Check Questions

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

- [ ] RUN-95 layout check passes or exception is documented.
- [ ] CCN \<= 10 for all touched functions or refactor/justify.
- [ ] No import-time side effects in library modules.
- [ ] Public APIs meet docstring requirements.
- [ ] Module size is below hard threshold or split applied.

#### Refactoring Readiness

- [ ] Complexity drivers list includes >= 3 objective triggers (e.g., CCN > 10, module size > soft
  threshold, import depth > 4, dependency count > 3).
- [ ] Proposed refactor reduces LOC or CCN by >= 20% and reduces dependency count by >= 1.
- [ ] Risk classification set (low/medium/high) and matching test scope planned.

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

---

## Appendices

Reference tables and extended examples. Use these when you need specifics or templates.

### Appendix A: Compatibility Matrix

Project-specific reference for Python 3.6-3.13 support; keep import paths stable.

| Feature                 | Native      | Backport                              | When                                 |
| ----------------------- | ----------- | ------------------------------------- | ------------------------------------ |
| Protocol                | 3.8+        | `typing_extensions`                   | Always import from typing_extensions |
| ParamSpec               | 3.10+       | `typing_extensions>=4.0`              | Decorator signatures                 |
| Literal                 | 3.8+        | `typing_extensions`                   | Always import from typing_extensions |
| TYPE_CHECKING           | 3.5.2+      | Built-in `typing`                     | Circular imports                     |
| cache / cached_property | 3.8+ / 3.9+ | Compat cache module (Appendix D)      | Always import from compat            |
| singledispatchmethod    | 3.8+        | Compat dispatch module (Appendix D)   | Always import from compat            |
| asynccontextmanager     | 3.7+        | Compat contextlib module (Appendix D) | Always import from compat            |
| nullcontext             | 3.7+        | Compat contextlib module (Appendix D) | Always import from compat            |
| importlib metadata      | 3.8+        | Compat metadata module (Appendix D)   | Always import from compat            |
| importlib resources     | 3.7+        | Compat resources module (Appendix D)  | Always import from compat            |
| ZoneInfo                | 3.9+        | Compat zoneinfo module (Appendix D)   | Always import from compat            |
| tomllib                 | 3.11+       | Compat toml module (Appendix D)       | Always import from compat            |

Key compat entrypoints: see Appendix D.

### Appendix B: Artifact Paths

All generated outputs live under the artifact root (`var/`). This map is project-specific reference.

| Path                 | Purpose                                            |
| -------------------- | -------------------------------------------------- |
| `var/artifacts/`     | Generated assets (docs, E2E outputs).              |
| `var/cache/`         | Pycache, pytest, Hypothesis, ruff, mypy caches.    |
| `var/data/`          | Local DBs and snapshots (DuckDB/SQLite).           |
| `var/evidence/`      | Evidence logs from policy/tests/examples.          |
| `var/reports/tests/` | JUnit, coverage.xml, htmlcov, Allure reports.      |
| `var/tools/`         | External tool runtime state (Airflow/Dagster/etc). |
| `var/tmp/`           | Scratch space.                                     |
| `var/venvs/`         | Local virtualenvs.                                 |

Root artifact examples (do not place at repo root; keep under `var/`):

- `.pytest_cache`
- `.coverage*`
- `.hypothesis`
- `.mypy_cache`
- `.ruff_cache`
- `.tox`
- `.venv` / `venv`
- `htmlcov`
- `junit.xml`

Test report outputs (examples):

- RUN-10 emits `summary.json` + `summary.md` under `var/reports/tests/`.
- Allure output defaults to `var/reports/tests/allure-results/` and
  `var/reports/tests/allure-report/`.
- JUnit and coverage XML default to `var/reports/tests/` unless overridden.

### Appendix C: Operational Flags and Commands

Env flags (opt-in suites and overrides):

- `DI_EFFECT_PROPERTY_TESTS=1` (property tests)
- `DI_EFFECT_IT_REAL=1` (real connector runs; requires service env)
- `DI_EFFECT_DIFF_BASE=<ref>` (diff coverage base ref override)
- `DI_EFFECT_SNAPSHOT_UPDATE=1` (snapshot updates)

Cache-routing hooks:

- `sitecustomize.py` routes pycache/Hypothesis storage into `var/`.
- `PYTHONPYCACHEPREFIX=var/cache/pycache` must be propagated to tool containers.

Fallback commands (when runbook registry is unavailable):

```bash
python -m scripts.run.run_policy
python -m scripts.run.run_tests
python -m scripts.checks.check_module_layout
python -m scripts.checks.check_py36_compat  # Python 3.6 syntax gate
python -m ruff check packages scripts tests examples tools docs conftest.py sitecustomize.py  # Python 3.7+
python -m ruff format --check packages/di-effect-core/src/di_effect_core
```

### Appendix D: SSOT Reference Map

Stable, high-value pointers for policies and registries referenced in this guide.

- SSOT root: `docs/ssot/`
- ADR-032 Compatibility Base Boundary: `docs/ssot/adr/ADR-032-COMPATIBILITY_BASE_BOUNDARY.md`
- Package Metadata Policy: `docs/ssot/guides/reference/07_PACKAGE_METADATA_POLICY.md`
- CLI Config Precedence: `docs/ssot/guides/reference/08_CLI_CONFIG_PRECEDENCE.md`
- Runbook Registry: `docs/ssot/guides/reference/05_RUNBOOK_REGISTRY.md`
- Module layout check: RUN-95 (`scripts/checks/check_module_layout.py`)
- Autonomy defaults registry: `rules/agents/AUTONOMY.md`
- Ecosystem Plan (tier boundaries): `docs/ssot/planning/00/01_ECOSYSTEM_PLAN.md`
- REGISTRY: `docs/ssot/REGISTRY.md`
- Design Style Guide: `docs/ssot/guides/design/01_DESIGN_STYLE_GUIDE.md`
- TypeVar registry: `packages/di-effect-core/src/di_effect_core/types.py`

### Key Policy Details (Project-Specific)

#### Compatibility boundary specifics:

- Compat boundary module: `di_effect_compat`.
- Legacy compat path is banned: `di_effect_compat.patches`.
- Map backend selection: `di_effect_compat.map_backend`.
- Project attrs wrapper: `di_effect_compat.attrs.frozen`.
- Key compat entrypoints: `attrs`, `cache`, `contextlib`, `dispatch`, `resources`, `toml`,
  `zoneinfo`, `metadata`, `constants`, `map_backend`.
- Typing backports: `typing_extensions` (Protocol/Literal/ParamSpec).

##### SSOT lint rules (SSOT-07/17/18/25):

- No CJK in SSOT docs.
- Do not use `<br>`, trailing `\\`, or unseparated thematic breaks.
- Keep heading levels and table columns consistent; escape `\\|` in table cells.
- No BOM; UTF-8 only.

###### SSOT metadata checks:

- SSOT-26 (metadata fields).
- SSOT-03 (REGISTRY).
- SSOT-09 (doc counts).

###### Package metadata specifics:

- Build system: `hatchling`.
- `requires-python`: `>=3.6,<3.14`.
- Wheel targets: `include = ["/src/<module>"]`, `sources = ["src"]`.

###### Dependency import policy:

- SSOT-16 (internal imports require declared pyproject deps).

###### TypeVar registry policy:

- SSOT-13 (central TypeVar registry).

###### Persistent map implementation:

- `pyrsistent` (structural sharing, used for immutable complex data).

###### Optional dependency helpers & updates:

- Helpers: `optional()` and `require_optional`.
- Requirement updates: RUN-61..63.

###### CLI shared options & prefix:

- `apply_cli_options` includes `--config`, `--config-section`, `--log-json`.
- Env prefix derives from script path (per CLI policy).
- CLI policy: SSOT-10 (Typer required; argparse banned).

###### Runbook gate map (Before Commit):

- Policy gate: RUN-01.
- Tests: RUN-10.
- Fast iteration: RUN-11 (no coverage, maxfail=1).
- Diff selection: RUN-12.
- Matrix: RUN-13 (3.6-3.13).
- Python 3.6 syntax: RUN-06.
- Type check: RUN-90 (mypy).
- Lint: RUN-91 (ruff).
- Format: RUN-92 (ruff format --check).
- Coverage: RUN-94.
- Layout: RUN-95 (module layout lint).

###### Conditional gates & checks:

- SSOT docs edits: SSOT-01/02/03/09/18/19/25/26 (or RUN-01).
- Dependencies/pyproject: RUN-02..05, RUN-08; internal deps -> SSOT-15/16.
- Dependency sync helpers: RUN-65..67.
- CLI scripts/options: SSOT-10/10A/10D/10E; RUN-37.
- Diff coverage gate: RUN-07 (requires `coverage.json`).
- Mutation gate: RUN-14 (mutmut).
- Repo hygiene: RUN-50/51/52.
- Docs build: RUN-16.

### Appendix E: Project Example Snippets

Project-flavored examples referenced in Layer 2. Do not copy import paths from them. Use Appendix D
for authoritative paths and policy details.

#### E.1 Protocol vs ABC

```python
from abc import ABC, abstractmethod
from typing import Any, List
from typing_extensions import Protocol, runtime_checkable


@runtime_checkable
class Serializable(Protocol):
    def to_dict(self) -> dict: ...


class User:
    def to_dict(self) -> dict:
        return {"name": "Alice"}


assert isinstance(User(), Serializable)  # OK


class BaseValidator(ABC):
    @abstractmethod
    def validate(self, value: Any) -> bool: ...
    def validate_batch(self, values: List[Any]) -> List[bool]:
        return [self.validate(v) for v in values]
```

#### E.2 Composition Over Inheritance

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

#### E.3 Strategy Pattern

```python
from typing import Any, List, Type, TypeVar
from typing_extensions import Protocol

T = TypeVar("T")


class CastStrategy(Protocol):
    def can_cast(self, value: Any, target: type) -> bool: ...
    def cast(self, value: Any, target: type) -> Any: ...


def cast(value: Any, target: Type[T], strategies: List[CastStrategy]) -> T:
    for s in strategies:
        if s.can_cast(value, target):
            return s.cast(value, target)
    raise TypeError(f"Cannot cast {type(value)} to {target}")
```

#### E.4 Observer Pattern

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

#### E.5 Adapter Pattern

```python
from typing import Any


class LegacyData:
    def get_user_info(self) -> Any:
        return {"userName": "Alice", "userAge": 30}


class ModernDataAdapter:
    def __init__(self, legacy: LegacyData) -> None:
        self._legacy = legacy

    def get_user(self) -> User:
        info = self._legacy.get_user_info()
        return User(name=info["userName"], age=info["userAge"])
```

#### E.6 DI 3-Layer Model

```python
# Layer 1: Protocol-Based (compile-time type safety)
from typing import Any


class DataProcessor:
    def __init__(self, storage: Serializable) -> None:
        self.storage = storage

    def process(self) -> dict:
        return self.storage.to_dict()


# Layer 2: Hook-Based (runtime extensibility)
from di_effect_core.hooks.core import hookimpl  # project hook system


class MetricsPlugin:
    @hookimpl
    def on_error(self, error: Any, phase: Any, context: Any) -> Any:
        log_metrics(error)


# Layer 3: Lazy Loading (optional dependencies)
from di_effect_core.optional import optional  # project optional-dep helper

pandas = optional("pandas", ">=1.0")


def process_data(data: Any) -> Any:
    if pandas.available:
        return pandas.DataFrame(data).groupby("key").sum()
    return manual_groupby(data)
```

#### E.7 Dependency Markers

```python
from di_effect_core.markers import ConfigKey, Inject, Param, Value  # project markers


class Service:
    def __init__(
        self,
        repo: Inject[Repo],  # DI dependency
        timeout: Param[int],  # runtime-only param
        region: Value[str],  # NameKey from param name
        dsn: ConfigKey[str],  # NameKey with "config." prefix
    ) -> None:
        self.repo = repo
        self.timeout = timeout
        self.region = region
        self.dsn = dsn
```

#### E.8 Lazy Cycle Break

```python
from di_effect_core.runtime.lazy import Lazy  # project Lazy wrapper
from di_effect_core.markers import Inject


class A:
    def __init__(self, b: Inject[Lazy["B"]]) -> None:
        self._b = b


class B:
    def __init__(self, a: Inject[Lazy[A]]) -> None:
        self._a = a

    def use_a(self) -> None:
        a = self._a.get()
        ...
```

#### E.9 Core Runtime Contracts

```python
from di_effect_core.computation import Computation  # core abstractions
from di_effect_core.runtime.effect import Effect
from di_effect_core.injector import Injector
from di_effect_core.markers import Param
from di_effect_core.result.core import Result


def handler(limit: Param[int]) -> Result[ValueError, int]:
    if limit < 0:
        return Result.failure(ValueError("limit must be >=0"))
    return Result.success(limit)


effect = Effect.pure(1).map(lambda x: x + 1)
result = effect.run({})  # Result[Exception, int]

comp = Computation.from_function(handler)
injector = Injector()
result = injector.run(comp, limit=1)
```

#### E.10 Naming Conventions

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

#### E.11 Module Structure

```python
"""Module docstring: what it does and how to use it."""

# 1. Imports: stdlib -> third-party -> first-party
import sys
from typing_extensions import Protocol
from myproject.core import base

# 2. Exports
__all__ = ["PublicClass", "public_function"]
# 3. Types & Constants
DEFAULT_TIMEOUT: int = 30


# 4. Public API
class PublicClass: ...


def public_function(): ...
def _private_helper(): ...


# 5. Module state (contiguous, last block)
_state = {}
```

#### E.12 Docstring Format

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

#### E.13 Type System

```python
from typing import TypeVar, overload, TYPE_CHECKING
from typing_extensions import Literal, ParamSpec, Protocol

# Generic: T = TypeVar('T')
# ParamSpec: Preserves decorator signatures
# @overload: Multiple signatures
# Literal: Restricted values ('lru', 'ttl')
# TYPE_CHECKING: Circular import fix (zero runtime cost)
```

#### E.14 Context Managers

```python
# Good: Automatic cleanup
with open("file.txt") as f:
    data = f.read()

# Bad: Leak risk
f = open("file.txt")
data = f.read()
f.close()  # May not execute
```

#### E.15 Attrs

```python
from di_effect_compat.attrs import frozen  # import path per Appendix D


@frozen
class Point:
    x: float
    y: float

    def translate(self, dx: float, dy: float) -> "Point":
        return Point(self.x + dx, self.y + dy)
```

#### E.16 EAFP vs LBYL

```python
# EAFP (default, Pythonic)
try:
    return obj.to_dict()
except AttributeError:
    return obj.__dict__

# LBYL (hot loops only, >1K iter/sec)
if hasattr(obj, "to_dict"):
    return obj.to_dict()
```

#### E.17 Caching

```python
from typing import Any
from di_effect_compat.cache import cache  # import path per Appendix D
from functools import lru_cache


# @cache: Pure functions, bounded domain <= 1K keys
@cache
def fibonacci(n: Any) -> Any:
    if n < 2:
        return n
    return fibonacci(n - 1) + fibonacci(n - 2)


# @lru_cache: Bounded cache, LRU eviction
@lru_cache(maxsize=1000)
def get_user(user_id: int) -> Any:
    return db.query(User).get(user_id)
```

#### E.18 Memory Optimization

```python
# __slots__: 40-50% memory for >1K instances
from typing import Any


class Point:
    __slots__ = ("x", "y")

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

#### E.19 MapBackend

```python
from di_effect_compat.map_backend import map_backend  # import path per Appendix D

state = map_backend()
state = state.set("key", "value")
```

#### E.20 Async Design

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

#### E.21 Performance Profiling

```python
# CPU: cProfile + pstats
import cProfile, pstats

profiler = cProfile.Profile()
profiler.enable()
expensive_function()
profiler.disable()
pstats.Stats(profiler).sort_stats("cumulative").print_stats(10)

# Memory: tracemalloc
import sys
import tracemalloc

tracemalloc.start()
# ... run code ...
snapshot = tracemalloc.take_snapshot()
for stat in snapshot.statistics("lineno")[:10]:
    sys.stdout.write(f"{stat.filename}:{stat.lineno} - {stat.size / 1024:.1f} KB\n")
```

### Appendix F: Full Decision Matrix (Reference)

#### F.1 Master Decision Matrix

##### Usage:\*\* Match your scenario -> Get decision + threshold + implementation reference \*\*Note:

Matrix entries are project-specific guardrails; follow section links and SSOT docs for authoritative
detail.

| Category                        | Condition                                       | Decision                                                           | Threshold                                                        | Code Ref                                                                     |
| ------------------------------- | ----------------------------------------------- | ------------------------------------------------------------------ | ---------------------------------------------------------------- | ---------------------------------------------------------------------------- |
| **Abstraction**                 |                                                 |                                                                    |                                                                  |                                                                              |
| When abstract?                  | 1st-2nd duplication                             | Concrete                                                           | 3rd use -> abstract                                              | [Section 2.1](#21-structural-patterns-protocol-abc-composition)              |
| Protocol or ABC?                | Default                                         | Protocol                                                           | 95% cases                                                        | [Section 2.1](#21-structural-patterns-protocol-abc-composition)              |
| Protocol or ABC?                | Need shared methods                             | ABC                                                                | Mixin pattern                                                    | [Section 2.1](#21-structural-patterns-protocol-abc-composition)              |
| Inheritance?                    | Depth > 3                                       | Composition                                                        | Max 3 levels                                                     | [Section 2.1](#21-structural-patterns-protocol-abc-composition)              |
| **Paradigm**                    |                                                 |                                                                    |                                                                  |                                                                              |
| OOP or FP?                      | Stateful entity                                 | OOP                                                                | Mutable state                                                    | [Section 2.1](#21-structural-patterns-protocol-abc-composition)              |
| OOP or FP?                      | Transform data                                  | FP                                                                 | Stateless                                                        | [Section 2.1](#21-structural-patterns-protocol-abc-composition)              |
| Data holder?                    | Simple value object (< 5 fields, public/reused) | Project attrs wrapper (Appendix D)                                 | No methods                                                       | [Section 3.1](#31-code-standards)                                            |
| **Type System**                 |                                                 |                                                                    |                                                                  |                                                                              |
| Type hints?                     | Public API                                      | Always                                                             | Contract required                                                | [Section 3.1](#31-code-standards)                                            |
| Type hints?                     | Private/script                                  | Optional                                                           | Internal only                                                    | [Section 3.1](#31-code-standards)                                            |
| `List[T]` or built-in generics? | Repo supports 3.6                               | `List[T]`                                                          | Always (3.6 parser)                                              | [Section 3.1](#31-code-standards)                                            |
| Circular import?                | Type hints                                      | `TYPE_CHECKING`                                                    | Zero runtime                                                     | [Section 3.1](#31-code-standards)                                            |
| TypeVars?                       | Core types                                      | Central registry (Appendix D)                                      | Always                                                           | [Section 3.1](#31-code-standards)                                            |
| Result type order?              | Framework API                                   | `Result[E, T]`                                                     | Always                                                           | [Section 2.6](#26-core-runtime-contracts-result-effect-computation-injector) |
| **Compatibility & Imports**     |                                                 |                                                                    |                                                                  |                                                                              |
| Runtime backports?              | Stdlib gap                                      | Compat boundary modules (Appendix A)                               | Always                                                           | [Section 3.1](#31-code-standards)                                            |
| Legacy compat path?             | Legacy compat path                              | Do not use; use compat boundary                                    | Always                                                           | [Section 3.1](#31-code-standards)                                            |
| Typing backports?               | Protocol/Literal/ParamSpec                      | Typing backports (Appendix D)                                      | Always                                                           | [Section 3.1](#31-code-standards)                                            |
| graphlib?                       | Graph algorithms                                | stdlib `graphlib` (Appendix A)                                     | Always                                                           | [Section 3.1](#31-code-standards)                                            |
| Package root export?            | Public API                                      | Do not export; import submodules                                   | Always                                                           | [Section 3.1](#31-code-standards)                                            |
| Public API map?                 | Core public API                                 | Update the API registry (Appendix D)                               | When adding API                                                  | [Section 3.1](#31-code-standards)                                            |
| **Packaging & Dependencies**    |                                                 |                                                                    |                                                                  |                                                                              |
| Internal import?                | `di_effect_*` cross-package                     | Declare pyproject dep (dependencies/optional)                      | Always                                                           | [Section 3.7](#37-package-metadata-and-dependency-policy)                    |
| Optional dependency?            | Extra/optional import                           | Optional-dep helpers + extras (Appendix D)                         | Always                                                           | [Section 3.7](#37-package-metadata-and-dependency-policy)                    |
| Tier boundary?                  | New internal deps                               | Update ecosystem plan (Appendix D)                                 | Always                                                           | [Section 3.7](#37-package-metadata-and-dependency-policy)                    |
| pyproject metadata change?      | PEP 621 fields                                  | Metadata gates/sync per policy (Appendix D)                        | Always                                                           | [Section 3.7](#37-package-metadata-and-dependency-policy)                    |
| **Performance**                 |                                                 |                                                                    |                                                                  |                                                                              |
| Optimize?                       | No data                                         | Don't                                                              | Profile first                                                    | [Section 3.3](#33-quality)                                                   |
| Optimize?                       | > 10ms + > 100 calls/s                          | Do optimize                                                        | User visible                                                     | [Section 3.3](#33-quality)                                                   |
| Optimize?                       | Memory > 100MB and growing unbounded            | Do optimize                                                        | Evidence required                                                | [Section 3.3](#33-quality)                                                   |
| EAFP vs LBYL?                   | Normal                                          | EAFP                                                               | Pythonic                                                         | [Section 3.2](#32-python-idioms)                                             |
| EAFP vs LBYL?                   | Hot loop > 1K iter/s                            | LBYL                                                               | No exception cost                                                | [Section 3.2](#32-python-idioms)                                             |
| List vs Generator?              | < 100K + multi-pass                             | List                                                               | Need index/len                                                   | [Section 3.2](#32-python-idioms)                                             |
| List vs Generator?              | > 100K OR one-pass                              | Generator                                                          | O(1) memory                                                      | [Section 3.2](#32-python-idioms)                                             |
| `__slots__`?                    | < 1K instances                                  | No                                                                 | Negligible                                                       | [Section 3.2](#32-python-idioms)                                             |
| `__slots__`?                    | > 1K instances                                  | Yes                                                                | 40-50% savings                                                   | [Section 3.2](#32-python-idioms)                                             |
| Cache?                          | Pure + \<= 1K keys                              | Compat cache decorator (Appendix D)                                | Cache unbounded; domain bounded                                  | [Section 3.2](#32-python-idioms)                                             |
| Cache?                          | Impure OR > 1K keys                             | `@lru_cache(N)` (`functools.lru_cache`)                            | Bounded LRU                                                      | [Section 3.2](#32-python-idioms)                                             |
| **Quality**                     |                                                 |                                                                    |                                                                  |                                                                              |
| Class size?                     | > 10 methods OR > 500 LOC                       | Split (SRP)                                                        | God object                                                       | [Section 3.3](#33-quality)                                                   |
| Function CCN?                   | > 10                                            | Extract subs                                                       | Too complex                                                      | [Section 3.3](#33-quality)                                                   |
| Module size?                    | Production/tests/scripts+examples               | Soft/hard thresholds                                               | 500/750, 800/1200                                                | [Section 3.3](#33-quality)                                                   |
| Module split?                   | Any split trigger in Module Split Strategy      | Split                                                              | Per strategy                                                     | [Module Split Strategy](#module-split-strategy-cohesion-first)               |
| Section dividers?               | Module structure                                | Require standard dividers                                          | >= 2 content sections (excluding imports); line count irrelevant | [Section 3.1](#31-code-standards)                                            |
| Class layout?                   | Class >200 LOC                                  | Add group headers + usage order                                    | >200 LOC                                                         | [Section 3.1](#31-code-standards)                                            |
| Public vs private?              | Library module defs                             | Public first; helpers after                                        | Always                                                           | [Section 3.1](#31-code-standards)                                            |
| Import-time expressions?        | Module top-level                                | Ban side-effect expressions (bootstrap-only exception for scripts) | Always                                                           | [Section 3.1](#31-code-standards)                                            |
| Coverage?                       | Line < 95%                                      | Add tests                                                          | Business logic                                                   | [Section 3.3](#33-quality)                                                   |
| Coverage?                       | Branch < 90%                                    | Edge cases                                                         | All paths                                                        | [Section 3.3](#33-quality)                                                   |
| Failure path coverage?          | P1-5 critical                                   | Add tests                                                          | > 80%                                                            | [Section 3.3](#33-quality)                                                   |
| Mutation tests?                 | Opt-in                                          | Mutation gate (Appendix D)                                         | Opt-in                                                           | [Section 3.3](#33-quality)                                                   |
| Doc?                            | Public API                                      | Always                                                             | Behavior+usage                                                   | [Section 3.3](#33-quality)                                                   |
| Doc?                            | Boilerplate                                     | Skip                                                               | `__eq__`/getters                                                 | [Section 3.3](#33-quality)                                                   |
| **Testing & Gates**             |                                                 |                                                                    |                                                                  |                                                                              |
| Canonical commands?             | Run/test ops                                    | Runbook registry (Appendix D)                                      | Always                                                           | [Section 1.2](#12-before-commit-checklist)                                   |
| Policy gate?                    | Pre-merge                                       | Policy gate (Appendix D)                                           | Always                                                           | [Section 1.2](#12-before-commit-checklist)                                   |
| Layout compliance?              | Module ordering/dividers                        | Layout check script (Appendix D)                                   | Always                                                           | [Section 3.1](#31-code-standards)                                            |
| Property tests?                 | Hypothesis                                      | Env flag (Appendix C)                                              | Opt-in                                                           | [Section 3.3](#33-quality)                                                   |
| Legacy tests?                   | Marked legacy                                   | Env flag (Appendix C)                                              | Opt-in                                                           | [Section 3.3](#33-quality)                                                   |
| Integration/E2E?                | Real connectors                                 | Env flag + service env (Appendix C)                                | Opt-in                                                           | [Section 3.3](#33-quality)                                                   |
| Matrix skips?                   | Default matrix                                  | Zero skips                                                         | Required                                                         | [Section 3.3](#33-quality)                                                   |
| Diff coverage?                  | Changed lines                                   | Diff coverage gate (Appendix D)                                    | When gating diffs                                                | [Section 3.3](#33-quality)                                                   |
| **CLI & Tooling**               |                                                 |                                                                    |                                                                  |                                                                              |
| CLI framework?                  | CLI surfaces                                    | Typer + shared CLI options (Appendix D)                            | Always                                                           | [Section 3.8](#38-cli-conventions-and-config-precedence)                     |
| Config precedence?              | CLI scripts                                     | CLI > env > config > defaults                                      | Always                                                           | [Section 3.8](#38-cli-conventions-and-config-precedence)                     |
| Completions/checks?             | CLI flags changed                               | CLI checks/completions (Appendix D)                                | Always                                                           | [Section 3.8](#38-cli-conventions-and-config-precedence)                     |
| **Anti-Patterns**               |                                                 |                                                                    |                                                                  |                                                                              |
| Abstract < 3 uses?              | Yes                                             | Inline                                                             | Rule of Three                                                    | [Section 2.1](#21-structural-patterns-protocol-abc-composition)              |
| Depth > 3?                      | Yes                                             | Composition                                                        | Max 3                                                            | [Section 2.1](#21-structural-patterns-protocol-abc-composition)              |
| > 20 params?                    | Yes                                             | Profiles                                                           | \<= 20                                                           | [Section 3.1](#31-code-standards)                                            |
| Import in class?                | Yes                                             | DI via `__init__`                                                  | Decouple                                                         | [Section 2.3](#23-dependency-injection-3-layer-model)                        |
| Doc < 90%?                      | Yes                                             | Add docstrings                                                     | >= 90%                                                           | [Section 3.3](#33-quality)                                                   |
| Optimize w/o data?              | Yes                                             | Profile first                                                      | Evidence                                                         | [Section 3.3](#33-quality)                                                   |
| **Autonomy**                    |                                                 |                                                                    |                                                                  |                                                                              |
| Need confirmation?              | Safe, low-risk change                           | Proceed; document assumptions                                      | Default                                                          | [Autonomous Execution](#autonomous-execution-agents)                         |
| Multiple options?               | More than one valid path                        | Pick safest default; note alternatives                             | Default                                                          | [Autonomous Execution](#autonomous-execution-agents)                         |
| Blocked?                        | Missing decision on one track                   | Continue independent work first                                    | Default                                                          | [Autonomous Execution](#autonomous-execution-agents)                         |
| **Refactoring**                 |                                                 |                                                                    |                                                                  |                                                                              |
| When?                           | (Impact x Freq)/Cost                            | > 15: Now, 10-15: Plan, < 10: Skip                                 | ROI                                                              | [Section 4.2](#42-refactoring-strategies)                                    |
| Risk?                           | < 1d isolated                                   | Low                                                                | Tests green                                                      | [Section 4.2](#42-refactoring-strategies)                                    |
| Risk?                           | 1-3d module                                     | Medium                                                             | +Integration                                                     | [Section 4.2](#42-refactoring-strategies)                                    |
| Risk?                           | 1-2w system                                     | High                                                               | +Flags+monitor                                                   | [Section 4.2](#42-refactoring-strategies)                                    |
| **DI**                          |                                                 |                                                                    |                                                                  |                                                                              |
| Type safety?                    | Yes                                             | Protocol DI                                                        | L1                                                               | [Section 2.3](#23-dependency-injection-3-layer-model)                        |
| Plugins?                        | Yes                                             | Hook DI                                                            | L2                                                               | [Section 2.3](#23-dependency-injection-3-layer-model)                        |
| Optional?                       | Yes                                             | Lazy load                                                          | L3                                                               | [Section 2.3](#23-dependency-injection-3-layer-model)                        |
| Param markers?                  | Constructor params                              | Inject/Param/Value/ConfigKey                                       | Always                                                           | [Section 2.4](#24-dependency-markers-and-parameter-semantics)                |
| DepKey?                         | Type vs name                                    | TypeKey for types; NameKey for config/aliases                      | Always                                                           | [Section 2.4](#24-dependency-markers-and-parameter-semantics)                |
| Lazy marker?                    | Param/Value/ConfigKey                           | Do not use; Lazy only with Inject                                  | Always                                                           | [Section 2.4](#24-dependency-markers-and-parameter-semantics)                |
| Cycles?                         | Strong-edge cycle                               | Error; break with Lazy                                             | Always                                                           | [Section 2.5](#25-lazy-dependencies-and-cycle-breaks)                        |
| Parallel resolve?               | Concurrency needed                              | AsyncInjector                                                      | I/O bound                                                        | [Section 2.5](#25-lazy-dependencies-and-cycle-breaks)                        |
| **Errors**                      |                                                 |                                                                    |                                                                  |                                                                              |
| Business failure?               | Domain validation                               | Result.failure                                                     | Always                                                           | [Section 2.6](#26-core-runtime-contracts-result-effect-computation-injector) |
| Framework failure?              | DI/config/registry                              | Error subclass                                                     | Always                                                           | [Section 2.6](#26-core-runtime-contracts-result-effect-computation-injector) |
| Validation?                     | Helper/normalize input                          | ValueError                                                         | Explicit                                                         | [Section 3.2](#32-python-idioms)                                             |
| Expected fail?                  | File/network                                    | EAFP                                                               | Pythonic                                                         | [Section 3.2](#32-python-idioms)                                             |
| Contract?                       | Type/null wrong                                 | TypeError                                                          | Fail fast                                                        | [Section 3.1](#31-code-standards)                                            |
| **Data**                        |                                                 |                                                                    |                                                                  |                                                                              |
| Immutable simple?               | Config                                          | Project attrs wrapper (Appendix D)                                 | < 5 fields                                                       | [Section 3.2](#32-python-idioms)                                             |
| Immutable complex?              | Versions                                        | Persistent map (Appendix D)                                        | 40-60% save                                                      | [Section 3.2](#32-python-idioms)                                             |
| Hot-path maps?                  | Core/runtime                                    | Map backend selection (Appendix D)                                 | MapBackend                                                       | [Section 3.2](#32-python-idioms)                                             |
| dict vs class?                  | Internal + ephemeral (< 3 fields)               | dict                                                               | Ad-hoc                                                           | [Section 3.1](#31-code-standards)                                            |
| dict vs class?                  | Public/reused OR >= 3 fields                    | Project attrs wrapper (Appendix D)                                 | Type safe                                                        | [Section 3.1](#31-code-standards)                                            |
| **Repo Hygiene**                |                                                 |                                                                    |                                                                  |                                                                              |
| Generated output?               | Any artifacts                                   | Artifact root only (Appendix B)                                    | Always                                                           | [Section 3.5](#35-repo-hygiene-and-artifact-policy)                          |
| Tool state?                     | Runtime data                                    | Artifact root tool state (Appendix B)                              | Always                                                           | [Section 3.5](#35-repo-hygiene-and-artifact-policy)                          |
| Root caches?                    | `.pytest_cache`, `.coverage*`                   | Never at root                                                      | Use cache-routing hooks (Appendix C)                             | [Section 3.5](#35-repo-hygiene-and-artifact-policy)                          |
| **Docs/SSOT**                   |                                                 |                                                                    |                                                                  |                                                                              |
| SSOT metadata?                  | SSOT docs                                       | Status + Last Updated + Reference map                              | Always                                                           | [Section 3.6](#36-documentation-and-ssot)                                    |
| Doc registry?                   | New SSOT doc                                    | Update REGISTRY + counts (Appendix D)                              | Always                                                           | [Section 3.6](#36-documentation-and-ssot)                                    |
| Doc style?                      | Diagrams/tables                                 | Follow design style guide                                          | Always                                                           | [Section 3.6](#36-documentation-and-ssot)                                    |
| Markdown rules?                 | SSOT docs                                       | Follow SSOT lint rules (Appendix D)                                | Always                                                           | [Section 3.6](#36-documentation-and-ssot)                                    |

### Appendix G: Glossary

- **ADR**: Architecture Decision Record; a short document capturing a key decision, rationale, and
  consequences.
- **Artifact root**: The `var/` tree where all generated outputs and tool state must live.
- **Compat boundary**: The single import path for backports and shims; callers must not
  version-check directly.
- **DI**: Dependency Injection; components declare dependencies and an injector provides them.
- **DRY**: Don't Repeat Yourself; eliminate redundant knowledge and duplicated logic.
- **Gate**: A required check or policy that must pass before merge/release.
- **MECE**: Mutually Exclusive, Collectively Exhaustive; categories must not overlap and must fully
  cover the domain.
- **Runbook**: A canonical, versioned set of commands for repeatable ops and verification.
- **SSOT**: Single Source of Truth; one authoritative place for a fact or policy.
- **TypeVar registry**: The central registry for shared TypeVars to prevent redefinition and drift.

---

## Document Metadata

- **Status:** Active
- **Version:** v11.32 2026-02-16
- **Last Updated:** 2026-02-16
- **Scope:** This repository (di-effect)
- **Primary Audience:** AI Agents (execution guidance)
