# Context and Rationale

Stable rationale and durable anchors. Machine facts live in the linked SSOT, ADR/DEC, TOML, JSON,
schema, or runbook owners.

---

## Contract

| Field     | Resolution                                                                                                                             |
| --------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| Authority | [rules/guidelines.md](../guidelines.md), [rules/lint/module_layout.schema.json](../lint/module_layout.schema.json), ADR/DEC, and SSOT. |
| Trigger   | A durable engineering rationale, threshold, style anchor, or layout interpretation is needed beyond the quick reference.               |
| Action    | Explain the stable reason, link to the machine owner for facts, and keep volatile command/config values out of this page.              |
| Evidence  | Module-layout gate, lint/format/type/test gates, linked SSOT owner, and guideline bundle/link checks after edits.                      |
| Stop      | Restating machine payloads, adding prose-only exceptions, preserving aliases/shims, or changing public architecture without ADR/DEC.   |

---

## Code Standards

### File Encoding and Line Endings

- Use UTF-8 without BOM and LF line endings.
- Python text writes must pass `newline='\n'` when the output is tracked or compared.

### Python-Portability Policy

- Python 3.6-3.13 compatibility is a design boundary, not a local patch.
- Use the Python-portability boundary and typing backports from the
  [SSOT Reference Map](appendices/ssot_reference_map.md).
- Do not add direct backport imports, call-site version checks, or
  `from __future__ import annotations`.
- Use `typing.List`, `typing.Dict`, and `typing.Tuple` forms in Python code parsed by Python 3.6.

### Python-Portability Boundary

- The approved compatibility boundary is
  [`packages/di-effect-compat`](../../packages/di-effect-compat) plus
  [`.config/tooling/repo/py36_compat.toml`][ref-1].
- Required dependencies fail fast. Optional extras use the project optional-dependency helpers and
  remain private module state.
- Map backend selection, cache helpers, importlib resources/metadata, contextlib backports, and
  typing compatibility route through this boundary.

### ADR Alignment

- Public API, package topology, policy, portability, or metadata changes must identify the governing
  ADR/DEC/SSOT owner before code changes.
- If the desired change conflicts with an accepted ADR/DEC, update the decision record first.

### Imports and Public API

- Import symbols from concrete modules: `from package.subpackage.module import Symbol`.
- Bind module namespaces with concrete imports: `import package.subpackage.module as local_name`.
- Do not project modules through package roots with `from package import module`.
- Same-package relative module binding is the narrow syntax exception.
- Boundary-only `__init__.py` files are docstring-only unless policy-approved package state is
  required.
- Concrete modules outside approved compatibility boundaries omit `__all__` and Exports sections.
- TypeVars live in the core TypeVar registry; do not redeclare or re-export them.

### Visibility: Packages, Modules, and Symbols

- Public package/module names do not start with `_`; private package/module names do.
- Cross-package imports must not traverse a `_private` path segment.
- Top-level symbols without `_` are public-surface candidates. Register intentional public API, or
  make the symbol private.
- Assigned facades, dependency handles, constants, type aliases, and protocol classes count as
  symbols for visibility governance.

### Non-negotiable Branch And Scope Rules

- Mutating branches are `task/<task-id>`.
- Staged paths must be a strict subset of non-empty `task.files`.
- Shared paths require one `shared_file_owner_task_id`.
- Task branches use scoped checks; integration/review uses full gates.
- `master` receives promotions from `dev` only.

### Naming

- Variables/functions: `snake_case`.
- Classes: `PascalCase`.
- Constants: `UPPER_SNAKE_CASE`.
- Private symbols: leading underscore.
- Protocols: capability adjective or `<Noun>Strategy`.
- Canonical symbol names are contract names; do not preserve removed names through aliases.
- Flat, suffix-heavy library module names should become semantic subpackages, owner slices, or role
  membranes before they hide hierarchy in one filename; tracked limits live in the module-layout
  schema.

### Module Structure

- Module docstring declares one responsibility.
- Imports are stdlib, third-party, first-party.
- Module layout, headers, thresholds, and import-time allowances are owned by
  [`rules/lint/module_layout.schema.json`](../lint/module_layout.schema.json).
- Module-layout normalization does not own generic import grouping or ordinary code-block
  whitespace; use ruff/isort for import formatting and
  `di-effect repo check layout python-blank-lines` for excessive blank-line runs.
- Do not add empty sections or section dividers as standalone churn.

### Module Layout By Context

- Library modules: docstring, imports, type checking, dependency guard, local imports,
  types/constants, exceptions, protocols, public API, private helpers, module state.
- Entrypoints/package CLI/tools/examples: imports, type checking, local imports, types/constants,
  config, CLI, public API, helpers, definitions/tests when applicable, module state, main,
  entrypoint.
- Tests: imports, type checking, test data, fixtures, fakes, helpers, tests, module state.
- `.githooks` Python follows the same section-layout and package-boundary discipline as package
  code.
- Framework entrypoints use only schema-declared import-time calls.

### Section Headers

- Header names are a closed schema vocabulary.
- Unknown headers fail for governed contexts.
- Each header owns exactly one concern; if content does not fit, split or update the schema.
- Helper sections are private-only except for CLI command/callbacks, `main()`, and explicitly
  supported teaching APIs in examples.

### Module Layout Compliance Workflow

1. Determine the context from the schema.
1. Map each top-level item to one schema header.
1. Omit empty sections.
1. Normalize with `di-effect repo normalize module-layout --apply` when reordering is noisy.
1. Run `di-effect repo check layout python-blank-lines` when whitespace churn is involved.
1. Run [RUN-95](../../docs/guides/reference/runbook-registry.md#code-quality-local).

### Public Vs Private Ordering

- Public API comes before private helpers.
- Helpers sections must not contain public symbols.
- If a helper serves one public entrypoint, nest or keep it adjacent.
- Do not introduce `__all__` or re-export metadata in concrete modules.

### Class Layout

- Class docstring, constants/type aliases, fields, initializer/post-init.
- Public properties/methods follow usage flow.
- Dunder methods stay with the behavior they implement.
- Private helpers come last.
- Classes over 200 LOC use one-line group comments, not divider blocks.

### Consistency Rule

- Any intentionally touched file must move toward its governed layout.
- If compliance expands scope substantially, narrow the mutation or split the task.
- Prose-only exceptions do not authorize layout drift.

### Style Cohesion

- Use the project section/divider style consistently within a file.
- Do not mix public/private blocks, unrelated concerns, or multiple divider styles.

### Section Divider Style

- Dividers are required when a module has at least two content sections excluding imports.
- Divider shape is:

  ```python
  # ============================================================================
  # Section Name
  # ============================================================================
  ```

- Dividers separate sections only; they do not separate consecutive definitions.
- Docstring-only modules do not need dividers.

### Logical Block Separation

- A logical block contains one concern.
- Blocks over 40 lines require a blank line or one-line group comment.
- Order blocks by narrative/usage flow, not alphabetical order.

### Docstring Format

- Public package functions/classes need docstrings.
- Operational command/tool/example top-level functions/classes need docstrings, including private
  helpers.
- Private package helpers omit docstrings only when behavior is self-evident.
- Google section labels are the standard: `Args:`, `Returns:`, `Raises:`, `Examples:`, `Notes:`.
- Docstrings are purpose-sized: short when the contract is obvious, longer only when callers need
  behavioral edge cases, operational rationale, or failure semantics to use the code correctly.
- Docstrings explain contract, edge cases, and rationale; they do not restate types, parameter
  names, or implementation steps.
- Structured module docstrings use compact `Responsibility:`, `Usage:`, and `Boundary:` lines when a
  single summary is insufficient.
- `pydoclint` enforces signature/docstring consistency and declared exceptions; `docstr-coverage`
  enforces repository coverage. Neither gate is a license to add filler prose.

### Formatting and Layout

- Use `ruff format` and `ruff check`; do not use black/flake8.
- Pass explicit paths or changed-file lists; do not format the repo root.
- Keep line length \<= 100.
- Function flow: guard/validate, normalize, core logic, side effects, return.

### Exception Handling

- Do not use bare `except` or broad `except Exception`.
- Use named exception tuples only at adapter/plugin/third-party boundaries.
- Optional dependency imports catch `ImportError` and project dependency errors.
- Use the project `require_callable` helper for adapter/plugin callability checks.
- Business failures use Result; framework failures raise typed exceptions at boundaries.

### Formatting Scope Guardrails

- Formatting outside task scope is a scope expansion.
- Stop and narrow paths when a formatter would touch unrelated files.

### Type System

- Use the project TypeVar registry for shared generics.
- Use `ParamSpec` for decorators, `@overload` for multiple signatures, `Literal` for constrained
  values, and `TYPE_CHECKING` for runtime cycle avoidance.
- Do not use Python 3.9+ built-in generic syntax in Python 3.6-parsed code.

---

## Python Idioms

### Context Managers

Use context managers for resources. Open text files with explicit encoding and newline when content
is tracked or compared.

### Attrs (Reduce boilerplate)

Use the project attrs wrapper for public data holders. Do not use `dataclasses` for repo-owned
contracts. Use dictionaries only for private, ephemeral maps.

### EAFP Vs LBYL

EAFP is the default. Use LBYL only in hot loops or when profiling shows exception cost inside an
optimization-trigger path.

### Caching

Use the Python-portability cache helper for pure, bounded-domain functions. Use bounded
`lru_cache(maxsize=N)` when domain size exceeds the small-cache threshold.

### Memory Optimization

Use `__slots__` for many instances, generators for large one-pass streams, and persistent maps when
structural sharing is required.

### MapBackend

Use the project MapBackend boundary for hot-path maps and versioned immutable state. Do not
hard-code backend packages at call sites.

### Async Design

Use async for I/O concurrency. Use processes/workers for CPU-bound work.

---

## Quality

### Testing Strategy

- Unit tests prove isolated behavior.
- Integration tests prove module boundaries.
- E2E tests prove business-critical paths.
- Property/E2E/real-service suites are opt-in and deselected by default.

### Coverage Thresholds

- Line coverage: >= 95% for business logic.
- Branch coverage: >= 90%.
- Critical paths: 100%.
- Mutation target: >= 80% where mutation testing is enabled.

### Module Size Thresholds (Soft-Hard)

- Library code: soft 600 lines, hard 900 lines.
- Operational code, examples, tools, `.githooks`, and framework entrypoints: soft 800, hard 1200
  lines.
- Tests: soft 800 lines, hard 1200 lines.

Soft threshold now fails as split-required debt. Hard threshold blocks the same change.

### Module Split Strategy (Cohesion-First)

Split when any trigger is true:

- LOC exceeds the soft threshold.
- Public classes > 2.
- Public functions > 8.
- Governed sibling modules at one level >= 8.

Steady-state shape:

- Single-file concept: `<concept>.py`.
- Multi-file concept: `<concept>/` with boundary-only `__init__.py`.
- Public entry surface: `<concept>/api.py` only when one facade is truly required.
- Shared private helpers: `_shared.py`.
- Shared types: `types.py`.
- Tests mirror the semantic package shape.

Do not keep `<concept>_<role>.py` sibling families in steady state.

### Failure Path Coverage

Critical failure paths cover factory errors, concurrent failures, cancellation, and adapter
failures. Use the stricter critical-path requirement when categories overlap.

### Test Layers And Gates

Default runs include unit and integration tests that do not require external services. Real
connector/service tests require explicit opt-in flags from
[Operational Flags and Commands](appendices/operational_flags_and_commands.md).

### Zero-Skip Rule

Default matrix runs must have zero skips. Opt-in suites are deselected, not skipped.

### Observability And Reports

Machine-readable test and policy output lives under [Artifact Paths](appendices/artifact_paths.md).
Chat summaries are not evidence.

### Diff Coverage

Generate coverage data through the test gate, then run the diff coverage gate from the
[SSOT Reference Map](appendices/ssot_reference_map.md).

### Mutation Testing

Mutation testing is opt-in and follows the runbook/SSOT gate map.

### Tests Vs Examples

Examples teach usage. Tests prove behavior. Behavior must never live only in examples.

### Test Hygiene

Use deterministic fixtures, reset shared injectors/state between tests, and keep external service
dependencies behind opt-in markers.

### Documentation Hierarchy

Documentation ownership:

- module docstring: module responsibility and usage;
- public class/function docstring: contract and edge cases;
- private helper docstring: only when behavior is non-obvious;
- SSOT doc: durable policy, registry, or runbook fact.

### Security Note

Do not place secrets, credentials, tokens, or sensitive data in docs, examples, docstrings, logs, or
evidence artifacts.

### Performance Profiling

Use CPU and memory profiling before performance changes. Keep profiling output under `var/`.

### Optimization Gates

Optimization requires profiling evidence plus at least one trigger:

- function > 10 ms and > 100 calls/s;
- user latency > 100 ms;
- memory > 100 MB and growing without bound.

---

## Core Principles

### SSOT (Single Source of Truth)

Each fact has one authority. All other surfaces point to it.

### MECE (Mutually Exclusive, Collectively Exhaustive)

Every concern has one home, and the set of homes covers the workflow.

### DRY (Don't Repeat Yourself)

Extract repeated behavior into the semantic owner. Do not preserve old names through aliases.

### SOLID

- Single Responsibility: one reason to change.
- Open/Closed: extend through protocols/hooks, not core modification.
- Liskov Substitution: implementations honor the advertised contract.
- Interface Segregation: small capability protocols.
- Dependency Inversion: depend on protocols and injected boundaries.

### Design Values

- Start concrete.
- Abstract at the third real duplication or when a refactor removes an existing duplicate owner.
- Keep the smallest public surface that satisfies the contract.

### Error Channel and Output Neutrality

- Business failures return `Result.failure`.
- Framework/programming failures raise typed exceptions at boundaries.
- Core returns data; telemetry and output are emitted by command, hook, or adapter layers.

---

## Repo Hygiene and Artifact Policy

- Generated output goes under `var/`.
- New top-level roots require SSOT approval.
- `tools/` is configuration and runtime substrate; runtime state lives under `var/`.
- Cache routing follows the hooks and env flags in
  [Operational Flags and Commands](appendices/operational_flags_and_commands.md).

---

## Documentation and SSOT

- SSOT docs live under [docs/](../../docs/README.md) and are registered in
  [docs/\_meta/registry.toml](../../docs/_meta/registry.toml).
- Governed SSOT markdown uses the metadata block defined in [Document Metadata](metadata.md).
- Style and link checks are run through the runbook registry.
- Docs build output goes under `var/`.

---

## Package Metadata and Dependency Policy

- Package metadata policy lives in
  [Package Metadata Policy](../../docs/guides/reference/package-metadata-policy.md).
- Direct internal imports require declared package dependencies.
- Optional dependencies use project optional-dependency helpers and extras metadata.
- Extras are MECE; `all` is derived from concrete extras.
- Do not hand-reorder pyproject metadata; use the generator/check path from the
  [SSOT Reference Map](appendices/ssot_reference_map.md).

### Sync And Gates

Run dependency, metadata, and package-layout gates through the
[runbook registry](../../docs/guides/reference/runbook-registry.md).

---

## CLI Conventions and Config Precedence

- Public command guidance converges on `di-effect ...`.
- CLI policy lives in [CLI Config Precedence](../../docs/guides/reference/cli-config-precedence.md).
- Shared options and precedence are owned by shared CLI utilities.
- Config precedence is CLI option, env var, config file, default.
- Do not add public direct-module or root-script invocation guidance.

[ref-1]: ../../.config/tooling/repo/py36_compat.toml
