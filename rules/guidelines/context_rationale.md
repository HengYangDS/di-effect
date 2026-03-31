# Layer 3: Context and Rationale

---

## Guidance

### Code Standards

#### File Encoding and Line Endings

- **Encoding**: UTF-8 (no BOM)
- **Line endings**: LF only
- When writing text files in Python, open with `newline='\n'`; do not rely on platform defaults.

#### Compatibility Policy (Python 3.6-3.13)

Compatibility is a design constraint, not a patch; keep import paths stable and centralize
version handling.

- Use the compatibility layer ([SSOT Reference Map](appendices/ssot_reference_map.md)) and typing
  backports; do not import backport
  packages directly.
- Use capability modules (single import path); do not add runtime version checks in call sites.
- The authoritative mapping lives in the
  [compatibility boundary ADR](../../docs/adr/accepted/adr-032-compatibility-base-boundary.md)
  ([SSOT Reference Map](appendices/ssot_reference_map.md)). See
  [Compatibility Matrix](appendices/compatibility_matrix.md) for the feature/backport matrix.

#### Compatibility Boundary (Project-Specific)

- The compat boundary is the sole import path for backports and runtime shims; do not import
  backport packages directly.
- Use stdlib import paths; the compat boundary provides fallbacks when stdlib coverage is missing
  (see [SSOT Reference Map](appendices/ssot_reference_map.md)).
- Compat shims preserve public names; avoid private alias re-exports or underscore renames unless an
  ADR/API change requires it.
- Required dependencies must fail fast when missing; fallbacks are only for optional extras (see
  [ADR-032](../../docs/adr/accepted/adr-032-compatibility-base-boundary.md)/
  [ADR-029](../../docs/adr/accepted/adr-029-mapbackend-strategy.md)).
- Non-canonical compat paths are banned; use capability modules instead
  ([SSOT Reference Map](appendices/ssot_reference_map.md)).
- Map backend selection must go through the compat boundary; do not hard-code backends
  ([SSOT Reference Map](appendices/ssot_reference_map.md)).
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
- Core public API additions update the API registry
  ([SSOT Reference Map](appendices/ssot_reference_map.md)).
- TypeVars are SSOT in the
  [TypeVar registry](../../packages/di-effect-core/src/di_effect_core/types.py)
  ([SSOT Reference Map](appendices/ssot_reference_map.md)); never redeclare or re-export them.

#### Visibility: Packages, Modules, and Symbols

#### Non-negotiable branch/scope rules

- Branch name: `task/<task-id>` only; other branches are rejected by hooks.
- Scope: staged paths must be a strict subset of `task.files`; `task.files` must be non-empty;
  untracked or renamed paths outside `task.files` are rejected.
- Auto-include: disabled (`auto_include_unrelated=false`, `auto_include_untracked=false`).
- Shared files: require a single `shared_file_owner_task_id`; only that task may commit shared paths.
- CI: task branches run scoped checks; full CI gates merges to dev/MR.
- Release promotion: `master` accepts promotions from `dev` only; hosted CI rejects direct
  task/feature branches.
- Public packages/modules use names without a leading underscore. Private packages/modules use a
  leading underscore and are internal-only.
- Private directories (prefix `_`) are package-internal; do not import them across package
  boundaries.
- Cross-package imports must target public module paths only; importing any path segment that starts
  with `_` outside the owning package is forbidden.
- `__all__` is the public export contract; only public symbols belong there, and private names must
  never be exported.

#### Naming

- Variables/functions: snake_case
- Classes: PascalCase
- Constants: UPPER_SNAKE_CASE
- Private: leading underscore
- Protocols: Adjective or NounStrategy Example (project-flavored): see
  [Project Example Snippets: Naming Conventions](appendices/project_example_snippets.md#naming-conventions).

#### Module Structure

- Module docstring: what it does and how to use it (see
  [Project Example Snippets: Docstring Format](appendices/project_example_snippets.md#docstring-format)
  for the module template).
- Imports order: stdlib -> third-party -> first-party.
- Exports: `__all__` lists exported symbols; top-level package roots keep `__all__` empty; private
  modules may set `__all__ = []`.
- Types and constants first; implementations last. Example (project-flavored): see Project Example
  Snippets: Module Structure.

#### Module Layout by Context (Enforced)

- Module docstring first line states a single responsibility; if it cannot, split per the Module
  Split Strategy.
- Repo-wide code governance is path-classified by
  [`rules/lint/module_layout.schema.json`](../lint/module_layout.schema.json); do not hardcode
  scope in checks. The schema is the SSOT for governed targets, context mapping, helper section
  names, size thresholds, split triggers, and narrow import-time exceptions.
- Library modules ([packages/](../../packages/)): docstring -> imports (if any) -> dependency guard (optional) ->
  **exports** (`__all__`, if any) -> types/constants -> exceptions/protocols -> public API (public
  defs) -> private helpers -> module state.
- Dependency guard = optional/backport import selection or runtime dependency gating; keep it free
  of business logic.
- If all imports are conditional, keep them inside the dependency guard and omit a separate Imports
  section.
- Optional `Type Checking` section (for `if TYPE_CHECKING`) comes immediately after Imports and
  before dependency guard/local imports.
- Tests ([tests/](../../tests/)): imports -> test data -> fixtures -> fakes -> helpers -> tests grouped by behavior;
  do not interleave helpers between tests.
- Entrypoints ([packages/](../../packages/) entrypoints): imports -> type checking (optional) -> local imports (if
  any) -> exports (if any) -> types/constants -> config -> CLI -> public API -> helpers -> module
  state -> Main. If a `__main__` block exists, a `main()` function is required, and both must live
  in the Main section.
- Operational framework entrypoints outside [`packages/`](../../packages/) also use the Entrypoint context: root
  [conftest.py](../../conftest.py), root [sitecustomize.py](../../sitecustomize.py),
  [docs/conf.py](../../docs/conf.py), executable `.githooks/*`, and any library
  helper promoted by a `__main__` guard.
- `.githooks/*.py` defaults to Library context unless a `__main__` guard promotes it to Entrypoint.
- Scripts/tools/examples ([`scripts/`](../../scripts/README.md), [`tools/`](../../tools/README.md),
  [`examples/`](../../examples/README.md)): imports -> type checking (optional) -> local
  imports (if any) -> exports (if any) -> types/constants -> config -> CLI -> public API (examples
  only, when teaching) -> helpers -> definitions (optional) -> tests (optional) -> module state ->
  Main. If a `__main__` block exists, a `main()` function is required, and both must live in the
  Main section.
- In scripts/tools/entrypoints that use Typer, define `app = typer.Typer(...)` and CLI
  option/argument constants in the CLI section, never in Imports or Config.
- In Typer scripts/tools/entrypoints, place `@app.command`/`@app.callback` functions in the CLI
  section; keep helper functions in Helpers, and keep Main limited to `main()` plus the
  `if __name__` block below.
- Script/tool helper visibility: scripts/tools allow public only for CLI command/callbacks and
  `main()`; all other helpers must be private (prefix `_`). Entrypoints may expose public framework
  hooks or exported callables in a Public API section, but Helpers remains private-only. Examples may
  expose public helpers only when they are the teaching API or referenced externally; otherwise keep
  helpers private. Shared helpers must live in a dedicated adjacent module (for example,
  [`scripts/run/policy/shared.py`](../../scripts/run/policy/shared.py)) with explicit exports, and
  public helpers belong in a Public API section (not Helpers).
- Scripts/tools/examples may include a `Definitions` section (for exported DAGs/graphs) before
  Tests/Module State; keep it limited to assembling exported definitions.
- Keep module state in one contiguous block at the end; do not interleave caches/config with public
  APIs.
- Import-time side effects (I/O, network, filesystem, env mutation) are banned in library modules;
  keep them in functions. **Exception:** orchestration definition modules (for example,
  `tools/**/flows` and [`tools/airflow/dags/`](../../tools/airflow/dags/)) may construct
  DAGs/Definitions at import time but must
  remain deterministic and side-effect-light (no I/O/network; `sys.path` bootstrap only if
  required).
- Entrypoints may use only schema-declared import-time calls. Current narrow exceptions are startup
  bootstrap calls such as `configure_pycache_prefix`,
  [sitecustomize.py](../../sitecustomize.py) invoking `_run_startup()`, and
  [docs/conf.py](../../docs/conf.py) invoking `warnings.filterwarnings(...)`. New exceptions
  require schema and SSOT
  updates first.
- Scripts include a bootstrap block only when they must set `sys.path` or call
  `configure_pycache_prefix`; otherwise omit it. Prefer shared bootstrap helpers; invoke from
  `main()`/CLI or definition builders, and keep the block \<= 10 lines with no other logic or
  imports.
- Omit any section that has no content; never create empty divider sections.
- Section ordering is schema-driven; update
  [`rules/lint/module_layout.schema.json`](../lint/module_layout.schema.json) when introducing new
  section headers.

#### Section Headers (Enforced)

- Section headers are a closed, context-specific vocabulary. Canonical names and ordering live in
  [`rules/lint/module_layout.schema.json`](../lint/module_layout.schema.json).
- Use exact Title Case names; do not abbreviate or pluralize. Header names are case-sensitive and
  must match the schema exactly. Allowed aliases are only those listed in the schema (currently
  `Types & Constants` -> `Types and Constants`).
- Each header has a content contract. Do not mix responsibilities across headers; if a section is
  empty, omit it entirely.
- Examples follow the same schema-bound header vocabulary as scripts. If a new header is required,
  update the schema and this section before introducing it in code.
- Unknown headers are violations for library/script/test/example contexts.
- Header names are exact strings: no trailing punctuation, no composite headers, no
  "Misc/Other/Utilities". If it does not fit, split the content or introduce a new schema entry.
- A header is present only if it has at least one top-level statement that belongs to its contract.
  Comment-only sections count as empty and must be removed.
- Use exactly one helper header per file: `Private Helpers` for library modules, `Helpers` for
  [`scripts/`](../../scripts/README.md), [`tests/`](../../tests/), and
  [`examples/`](../../examples/README.md).
- When an item could belong to multiple headers, use the intent table below and keep `__all__` in
  Exports. Do not move constants/types into Public API solely to make them "feel public".

Header order (canonical):

- Library ([packages/](../../packages/)): Imports -> Type Checking -> Dependency Guard -> Local Imports -> Exports ->
  Types and Constants -> Exceptions -> Protocols -> Public API -> Private Helpers -> Module State
- Entrypoint ([packages/](../../packages/) entrypoints): Imports -> Type Checking -> Local Imports -> Exports -> Types
  and Constants -> Config -> CLI -> Public API -> Helpers -> Module State -> Main
- Script ([scripts/](../../scripts/README.md)): Imports -> Type Checking -> Local Imports -> Exports -> Types and Constants ->
  Config -> CLI -> Public API -> Helpers -> Definitions -> Tests -> Module State -> Main
- Tool ([tools/](../../tools/README.md)): same as Script
- Example (examples/): same as Script
- Test (tests/): Imports -> Type Checking -> Test Data -> Fixtures -> Fakes -> Helpers -> Tests ->
  Module State

Header intent (what belongs where):

- Imports: top-level, always-on imports only (stdlib -> third-party -> first-party). No runtime
  logic.
- Type Checking: `if TYPE_CHECKING:` blocks and typing-only imports/constants. No runtime imports
  or logic.
- Dependency Guard: optional/backport gating and dependency selection (for example,
  `try/except ImportError`, `optional(...)`, or version switches). Keep free of business logic.
- Local Imports: runtime or late imports to avoid cycles/heavy deps. Keep minimal and justified.
- Exports: `__all__` only. When dividers are used, `__all__` must be defined inside Exports and the
  section must contain no other top-level statements.
- Types and Constants: type aliases, module constants, and simple type containers (for example,
  `TypedDict`/`NamedTuple`/`Enum`). No behavior.
- Exceptions: custom exception classes only.
- Protocols: `Protocol` definitions only.
- Config: configuration defaults, env var keys, and config dataclasses. No I/O.
- CLI: CLI app instance, option/argument constants, and command/callback functions.
- Public API: exported functions/classes meant for external use (or teaching API in examples).
- Private Helpers / Helpers: private helpers, fixtures, factories, utilities. Must not contain
  public defs.
- Test Data: static datasets or parameters used by tests.
- Fixtures: pytest fixtures and setup/teardown helpers.
- Fakes: test doubles (`Fake*`, `Stub*`, `Mock*`, `Spy*`).
- Tests: test functions/classes only.
- Main: `main()` and the `if __name__ == '__main__':` block only.
- Definitions: exported DAGs/flows/graphs; must be deterministic and side-effect-light.
- Module State: module-level caches, registries, singleton clients, feature flags; keep contiguous
  at end.

Header tie-breakers (if multiple could apply):

- `__all__` and re-export metadata always belong in Exports.
- Exception classes always belong in Exceptions, even when part of the public API.
- Protocols always belong in Protocols, even when part of the public API.
- Type aliases and simple type containers always belong in Types and Constants.
- Public API contains callable/instantiable behavior only (functions/classes), never constants,
  exceptions, protocols, or type aliases.
- Module State is for runtime/mutable state; if it is a constant/config default, it belongs in
  Types and Constants or Config.

#### Module Layout Compliance Workflow (Humans + Agents)

1. Determine context from the schema target map; do not infer from ad hoc path prefixes alone.
1. Enumerate required sections and map each top-level item to exactly one header intent.
1. Apply standard divider blocks; keep section order per schema; omit empty sections.
1. If a new header is required, update
   [`rules/lint/module_layout.schema.json`](../lint/module_layout.schema.json) and this section
   before introducing it in code. If you cannot update the schema, stop and ask.
1. Use `python -m scripts.maintenance.normalize_module_layout --apply` when reordering or divider
   spacing would be noisy.
1. Run [RUN-95](../../docs/guides/reference/runbook-registry.md#code-quality-local). For direct
   invocation, use `DI_EFFECT_MODULE_LAYOUT_FULL=1` for full scans;
   [`RUN-01 --mode full`](../../docs/guides/reference/runbook-registry.md#policy--quality-gates)
   already preserves repo-wide module-layout semantics.

#### Public vs Private Ordering (Enforced)

- Applies to library modules ([`packages/`](../../packages/)). [`scripts/`](../../scripts/README.md),
  [`tests/`](../../tests/), and [`examples/`](../../examples/README.md) follow their context layout.
- Public = top-level symbol without a leading underscore that is intended for import/use outside the
  module. Private = leading underscore or nested helper that is not part of the API surface.
- Public API comes first; private helpers follow. Helpers sections must be private-only; public
  functions/classes may not live under Helpers.
- If a helper is used by exactly one public entrypoint, nest it inside that entrypoint; otherwise
  keep helpers in the private section.
- Keep `__all__` in sync with public definitions; do not export private names.
- Dunder methods stay with their owning class; do not interleave unrelated private helpers between
  public methods.
- In [`scripts/`](../../scripts/README.md) and [`tools/`](../../tools/README.md), only CLI
  command/callbacks and `main()` are public; all other helpers are private.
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
- Verify layout compliance with
  [RUN-95](../../docs/guides/reference/runbook-registry.md#code-quality-local)
  ([SSOT Reference Map](appendices/ssot_reference_map.md)).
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

- Do not insert blank lines between the divider line and the section header line inside a divider
  block.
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

- **Scope**: Required for module-level public functions/classes in [`packages/`](../../packages/).
  Methods only need
  docstrings when behavior is non-obvious or they represent an external contract.
- **Context-specific rule**:

  - [`packages/`](../../packages/) (library): public top-level functions/classes require docstrings; private helpers
    may omit only when behavior is self-evident.
  - [`scripts/`](../../scripts/README.md) + [`tools/`](../../tools/README.md) (operational): all top-level functions/classes require docstrings,
    including private helpers (default one-line unless non-obvious).
  - [`examples/`](../../examples/README.md) (teaching): all top-level functions/classes require docstrings; follow
    [`examples/CONTRIBUTING.md`](../../examples/CONTRIBUTING.md) module template + Google style.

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

- **Private helper rule**: Default to a one-line summary. Use multi-line only when the helper has
  non-obvious behavior (side effects, branching semantics, or error contracts). If a private
  docstring is multi-line, it **must** include a `Notes:` or `Raises:` section to justify why a
  one-line summary is insufficient.
- **Decision tree**: Self-evident behavior -> omit or one-line. Non-obvious behavior or error
  contract -> multi-line with `Notes:` or `Raises:`. If neither applies, collapse to one line.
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
- **Comment intent**: Explain why, constraints, invariants, or performance/security rationale.
- **Comment placement**: Keep comments adjacent to the smallest block they explain; avoid narrative
  paragraphs and trailing commentary.
- Module docstring template (enforced for [packages/](../../packages/)):

  - Line 1: single-responsibility summary.
  - Then 2-3 labeled lines in this order, one sentence each:

    - `Responsibility:` what the module owns and **why** it exists (include a rationale clause).
    - `Usage:` how callers use the module (high-level, not API enumeration).
    - `Boundary:` what is out of scope or intentionally not handled.

  - Keep module docstrings 4-6 lines total; move detailed lists to SSOT docs.
  - Avoid repeating public class/function names unless needed to disambiguate. Example
    (project-flavored): see
    [Project Example Snippets: Docstring Format](appendices/project_example_snippets.md#docstring-format).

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
- Use TYPE_CHECKING to prevent runtime import cycles. Example (project-flavored): see
  [Project Example Snippets: Type System](appendices/project_example_snippets.md#type-system).

Use `typing.List/Dict/Tuple` for annotations; built-in generics (`list[T]`, `dict[K, V]`) are 3.9+
only. Do not use `from __future__ import annotations` to preserve Python 3.6 parsing compatibility.

### Python Idioms

#### Context Managers (Always for resources, see Quick Ref)

- Always use context managers for resources; do not manually open/close. Example
  (project-flavored): see
  [Project Example Snippets: Context Managers](appendices/project_example_snippets.md#context-managers).

#### Attrs (Reduce boilerplate)

Project standard: use the
[project attrs wrapper](../../packages/di-effect-compat/src/di_effect_compat/attrs.py)
([SSOT Reference Map](appendices/ssot_reference_map.md)) for data holders; do not use
`dataclasses`. Use dict only for internal, ephemeral maps without a public contract. Example
(project-flavored): see [Project Example Snippets: Attrs](appendices/project_example_snippets.md#attrs).
`cached_property` relies on `__dict__` on older Python; do not use slots-only classes with it.

#### EAFP vs LBYL

- EAFP is default; use LBYL only for loops > 1K iterations/sec or when called inside an
  optimization-trigger function. Example (project-flavored): see
  [Project Example Snippets: EAFP vs LBYL](appendices/project_example_snippets.md#eafp-vs-lbyl).

#### Caching

- Use compat cache for pure functions with bounded domains (\<= 1K distinct keys).
- Use `functools.lru_cache(maxsize=N)` for larger but still bounded domains. Example
  (project-flavored): see
  [Project Example Snippets: Caching](appendices/project_example_snippets.md#caching).

#### Memory Optimization

- Use `__slots__` when expected instances > 1K.
- Use generators for streams > 100K items or one-pass processing.
- Use persistent maps when you require structural sharing across versions. Example
  (project-flavored): see
  [Project Example Snippets: Memory Optimization](appendices/project_example_snippets.md#memory-optimization).

#### MapBackend (Hot Path Maps)

Use [MapBackend](../../packages/di-effect-compat/src/di_effect_compat/map_backend.py) for maps used
in functions that meet the optimization trigger or are on critical paths; select the `immutables`
backend when installed, otherwise fall back per the compat policy
([SSOT Reference Map](appendices/ssot_reference_map.md)). Example (project-flavored): see
[Project Example Snippets: MapBackend](appendices/project_example_snippets.md#mapbackend).

#### Async Design (I/O-bound only)

- Use async for I/O-bound work; use multiprocessing for CPU-bound work. Example
  (project-flavored): see
  [Project Example Snippets: Async Design](appendices/project_example_snippets.md#async-design).

### Quality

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

#### Module Size Thresholds (Soft-Hard)

- Library code: soft 600 lines, hard 900 lines.
- Operational code (entrypoints, scripts, tools, examples, `.githooks`, root framework entrypoints,
  docs config): soft 800 lines, hard 1200 lines.
- Tests: soft 800 lines, hard 1200 lines.

Soft threshold: split required per the Module Split Strategy and now fails as a hard gate. Hard
threshold: split in the same PR, no exception, and always fails.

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
- Opt-in suites are gated by env flags
  ([Operational Flags and Commands](appendices/operational_flags_and_commands.md)); do not import
  opt-in deps at module import time (import inside the test/fixture).
- Real connector runs require explicit opt-in plus service env vars
  ([Operational Flags and Commands](appendices/operational_flags_and_commands.md)).

#### Zero-Skip Rule

Default matrix runs must be green with **zero skips**. Opt-in suites are deselected (not skipped).

#### Observability and Reports

- Tests must emit machine-readable summaries/reports under the test-report path
  ([Artifact Paths](appendices/artifact_paths.md)).
- Keep all outputs under the artifact root (see repo hygiene).

#### Diff Coverage

- Generate `coverage.json` via the test gate, then run the diff coverage gate
  ([SSOT Reference Map](appendices/ssot_reference_map.md)).
- Use the diff-base override env flag when the default base is not correct
  ([Operational Flags and Commands](appendices/operational_flags_and_commands.md)).

#### Mutation Testing

Mutation gate is opt-in and requires `mutmut`
([SSOT Reference Map](appendices/ssot_reference_map.md)).

#### Tests vs Examples

Examples are narrative; tests verify behavior. Never leave a behavior only in examples.

#### Test Hygiene

- Use the shared `build_test_injector()` harness for deterministic overrides.
- If you use the default `di` injector, call `di.reset()` between tests.
- Snapshot updates are opt-in
  ([Operational Flags and Commands](appendices/operational_flags_and_commands.md)).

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

- Use cProfile/pstats for CPU and tracemalloc for memory. Example (project-flavored): see Project
  Example Snippets: Performance Profiling.

#### Optimization Gates (must pass BOTH)

- Profiling evidence collected (cProfile/tracemalloc)
- At least one trigger is true:

  - Function > 10ms AND > 100 calls/s (> 1s total impact)
  - OR memory > 100MB AND growing unbounded
  - OR user latency > 100ms (perceptible delay)

### Core Principles

#### SSOT (Single Source of Truth)

Each concept has exactly one authoritative definition. All references point to it.

#### MECE (Mutually Exclusive, Collectively Exhaustive)

Complete coverage, no overlap. Every concern has exactly one home.

#### DRY (Don't Repeat Yourself)

Extract and abstract common patterns. Single point of change.

#### SOLID (See [Structural Patterns](implementation_reference.md#structural-patterns-protocol-abc-composition), [Behavioral Patterns](implementation_reference.md#behavioral-patterns-strategy-observer-adapter), and [Dependency Injection](implementation_reference.md#dependency-injection-3-layer-model) for implementation patterns)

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
  subclasses; convert only at boundaries
  ([ADR-028](../../docs/adr/accepted/adr-028-error-channel-policy.md)).
- **Output**: Core returns data only; emit telemetry via hooks/plugins
  ([ADR-011](../../docs/adr/accepted/adr-011-observability-strategy.md)).

### Repo Hygiene and Artifact Policy

Keep the repo root clean; all generated output goes under the artifact root
([Artifact Paths](appendices/artifact_paths.md)). Rationale: keep working trees diff-stable and CI
reproducible. Canonical output map: [Artifact Paths](appendices/artifact_paths.md).

#### Rules:

- Never create root artifacts (examples in [Artifact Paths](appendices/artifact_paths.md)).
- Do not add new top-level roots without updating architecture/SSOT; keep the root stable.
- [`tools/`](../../tools/README.md) is config-only; runtime state lives under the artifact root
  ([Artifact Paths](appendices/artifact_paths.md)).
- Use project cache-routing hooks
  ([Operational Flags and Commands](appendices/operational_flags_and_commands.md)).
- Use repo hygiene scripts per the [runbook registry](../../docs/guides/reference/runbook-registry.md)
  ([SSOT Reference Map](appendices/ssot_reference_map.md)).

### Documentation and SSOT

SSOT documents live under the SSOT root ([`docs/`](../../docs/README.md); [SSOT Reference Map](appendices/ssot_reference_map.md))
and are policy-gated. Rationale: SSOT prevents conflicting guidance and enables automated
validation. **SSOT metadata (required):**

- After H1: place one contiguous metadata block before any body text.
- Inside that block, use top-level single-line `- **Key**:` bullets only.
- Required keys: **Status**, **Last Updated/Date**, **Reference map** (domain map or parent doc for
  split sections); see [Document Metadata](metadata.md) for the parser-stable contract.
- Docs must be registered in [REGISTRY](../../docs/_meta/registry.toml)
  ([SSOT Reference Map](appendices/ssot_reference_map.md)) with Doc IDs.
- Maintain doc counts after edits ([SSOT Reference Map](appendices/ssot_reference_map.md)).
  **Style rules:**
- Use ATX headings only; keep heading hierarchy intact.
- Use `---` only between H2 sections (and to close front matter); do not use between H3/H4 sections.
- Follow Mermaid/table/code conventions in the
  [Design Style Guide](../../docs/guides/design/design-style-guide.md)
  ([SSOT Reference Map](appendices/ssot_reference_map.md)).
- Use numeric prefixes once (folder or file, not both); never renumber existing docs. **Lint rules
  (SSOT):**
- Follow SSOT lint rules in full; see [SSOT Reference Map](appendices/ssot_reference_map.md). Run
  SSOT checks per the [runbook registry](../../docs/guides/reference/runbook-registry.md). Docs
  build output goes to the artifact root ([Artifact Paths](appendices/artifact_paths.md)); see the
  docs build gate in [SSOT Reference Map](appendices/ssot_reference_map.md).

### Package Metadata and Dependency Policy

Package metadata is SSOT in the
[Package Metadata Policy](../../docs/guides/reference/package-metadata-policy.md)
([SSOT Reference Map](appendices/ssot_reference_map.md)). Rationale: consistent metadata and
explicit deps prevent drift and surprise breakages. **PEP 621 metadata (SSOT):**

- Keep version, `requires-python`, license, readme, authors, and build-system uniform; see policy
  specifics in [SSOT Reference Map](appendices/ssot_reference_map.md). **pyproject layout
  (SSOT):**
- Section order, dependency grouping, and extras ordering must follow the
  [Package Metadata Policy](../../docs/guides/reference/package-metadata-policy.md)
  ([SSOT Reference Map](appendices/ssot_reference_map.md)).
- Never hand-reorder pyproject sections or dependency groups; use the layout generator/check in
  [SSOT Reference Map](appendices/ssot_reference_map.md).
- Compatibility packages group dependencies by capability (foundation, immutables, async/context,
  decorators/dispatch, importlib metadata/resources, graph/timezone, TOML) rather than Python
  version order.
- For conditional variants of the same dependency, list the baseline (smaller Python) constraint
  first and the modern constraint second; keep variants adjacent.
- Version ranges always use ascending bounds (`>=min,<max`) for both `requires-python` and
  dependency specifiers. **Dependency rules:**
- Declare direct deps only; transitive deps are not a contract.
- Internal imports (`di_effect_*`) require pyproject deps (dependencies/optional-dependencies);
  enforce via policy checks ([SSOT Reference Map](appendices/ssot_reference_map.md)).
- Dependency marker sets must be consistent across packages; do not mix marker variants for the same
  dependency.
- Within a package, a dependency must use the same marker set across dependency groups (dependencies
  vs extras).
- Optional deps must use project optional-dep helpers and be declared in extras with minimum
  versions; see [SSOT Reference Map](appendices/ssot_reference_map.md) for details.
- Optional dependency handles created via `optional()` are private module state; prefix with `_` and
  do not export.
- Extras are MECE; `all` is the union of extras and must be complete and consistent across packages.
- `all` is derived from extras; list only `{package}[extra]` entries and never raw dependencies.
- `all` must list extras in the same order they appear in `project.optional-dependencies`.
- Tier boundaries follow the
  [Ecosystem Plan](../../docs/planning/ecosystem/eco-001-ecosystem-plan.md)
  ([SSOT Reference Map](appendices/ssot_reference_map.md)); update it when internal deps change.

#### Sync & gates:

- Use dependency/metadata gates and sync helpers per the
  [runbook registry](../../docs/guides/reference/runbook-registry.md)
  ([SSOT Reference Map](appendices/ssot_reference_map.md)).

### CLI Conventions and Config Precedence

CLI guidance is SSOT in the
[CLI Config Precedence](../../docs/guides/reference/cli-config-precedence.md) doc
([SSOT Reference Map](appendices/ssot_reference_map.md)). Rationale: stable CLI contracts and
precedence reduce environmental surprises. **Framework & options:**

- Use Typer (shared CLI utilities); argparse is banned
  ([CLI Config Precedence](../../docs/guides/reference/cli-config-precedence.md)).
- Apply shared options and precedence rules defined by the
  [CLI Config Precedence](../../docs/guides/reference/cli-config-precedence.md) policy.
- Config precedence: CLI options > env vars > config file > defaults. **Checks & tooling:**
- Run CLI checks per policy
  ([CLI Config Precedence](../../docs/guides/reference/cli-config-precedence.md)).
- Update completions per runbook; use the CLI scaffolding tool when adding or renaming CLI
  commands ([CLI Config Precedence](../../docs/guides/reference/cli-config-precedence.md)).
