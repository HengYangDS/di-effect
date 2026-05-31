# Context and Rationale

Stable rationale anchors for engineering decisions. This page is intentionally compact: facts live
in the linked SSOT, schema, runbook, ADR/DEC, or package owner.

---

## Contract

| Field     | Resolution                                                                                                                                     |
| --------- | ---------------------------------------------------------------------------------------------------------------------------------------------- |
| Authority | [Development Guidelines](../../guidelines.md), [module-layout schema](../../lint/module_layout.schema.json), ADR/DEC records, and linked SSOT. |
| Trigger   | A durable rationale, threshold interpretation, or legacy anchor must remain linkable beyond the quick reference.                               |
| Action    | State the stable reason, link to the owner for facts, and move lookup-heavy material to reference pages or SSOT.                               |
| Evidence  | `di-effect control-plane check guide`, module-layout gates, docs fast checks, guideline bundle checks, and linked owner gates.                 |
| Stop      | Restating machine payloads, adding prose-only exceptions, preserving aliases/shims, or growing this page into a catch-all.                     |

---

## Code Standards

Code standards exist to keep public contracts concrete and machine-checkable.

### Python Runtime Boundary

- Python 3.12 is the active runtime floor.
- Use Python 3.12 stdlib APIs directly; do not add local stdlib wrappers or call-site version
  checks.
- Required dependencies fail fast. Optional extras stay behind private optional-dependency helpers.
- Retired compatibility surfaces such as `di_effect_foundation` remain forbidden.

### Imports and Public API

- Import symbols from concrete modules.
- Bind module namespaces with concrete imports.
- Do not project modules through package roots or add forwarding package roots.
- Public-looking symbols must be intentional by name, section placement, and registry ownership.
- Boundary-only `__init__.py` files are docstring-only unless policy-approved package state is
  required.

### Module Structure

Module layout is schema-owned by [module-layout schema](../../lint/module_layout.schema.json).

- A module docstring declares one responsibility.
- Sections are semantic owner boundaries, not decoration.
- Omit empty sections.
- Normalize with `di-effect repo normalize module-layout --apply --changed-only` when ordering is
  noisy.

### Type System

- Use the project TypeVar registry for shared generics.
- Prefer native Python 3.12 type syntax when it improves readability and keeps public contracts
  stable.
- Use `ParamSpec` for decorators, `@overload` for multiple signatures, `Literal` for constrained
  values, and `TYPE_CHECKING` for runtime cycle avoidance.

### Attrs (Reduce boilerplate)

Use the project attrs wrapper for public data holders. Do not use `dataclasses` for repo-owned
contracts. Dictionaries are acceptable only for private, ephemeral maps.

---

## Implementation Rationale

### Error Channel and Output Neutrality

- Business failures return `Result.failure`.
- Framework/programming failures raise typed exceptions at boundaries.
- Core returns data; commands, hooks, adapters, and plugins own output and telemetry.

### Dependency Injection

- Start with type-level contracts.
- Add hooks only when there is a real extension point.
- Lazy-load optional dependencies through explicit boundaries.
- Dependency parameters must make semantics visible: `Inject`, `Param`, `Value`, or `ConfigKey`.

### Canonical Naming

Canonical names are contract names. Do not preserve removed names through aliases, shell wrappers,
or deprecated forwarding modules.

---

## Quality Thresholds

### Module Size Thresholds (Soft-Hard)

| Surface                                                   | Soft Stop | Hard Stop  |
| --------------------------------------------------------- | --------- | ---------- |
| Library code                                              | 600 lines | 900 lines  |
| Operational code, examples, tools, hooks, and entrypoints | 800 lines | 1200 lines |
| Tests                                                     | 800 lines | 1200 lines |

Soft threshold fails as split-required debt. Hard threshold blocks the same change.

### Module Split Strategy (Cohesion-First)

Split when any trigger is true:

- LOC exceeds the soft threshold.
- Public classes exceed 2.
- Public functions exceed 8.
- Governed sibling modules at one level reach 8.

Steady-state shape:

- Single-file concept: `<concept>.py`.
- Multi-file concept: `<concept>/` with boundary-only `__init__.py`.
- Public facade: `<concept>/api.py` only when one facade is truly required.
- Shared private helpers: `_shared.py`.
- Shared types: `types.py`.
- Tests mirror semantic package shape.

Do not keep `<concept>_<role>.py` sibling families as steady-state structure.

### Coverage and Failure Paths

- Business logic targets >= 95% line and >= 90% branch coverage.
- Critical paths require 100% coverage.
- Failure paths cover factory errors, concurrent failures, cancellation, and adapter failures.
- Opt-in suites are deselected by default; default matrix runs must have zero skips.

### Optimization Gates

Optimization requires profiling evidence plus at least one trigger:

- function > 10 ms and > 100 calls/s;
- user latency > 100 ms;
- memory > 100 MB and growing without bound.

Profiling output belongs under `var/`.

---

## Rule Principles

### SSOT (Single Source of Truth)

Each fact has one owner. All other surfaces point to it.

### MECE (Mutually Exclusive, Collectively Exhaustive)

Every concern has one home, and the set of homes covers the workflow.

### DRY (Don't Repeat Yourself)

Extract repeated behavior into the semantic owner. Do not preserve old names through aliases.

### Design Values

- Start concrete.
- Add abstraction only when it removes real duplication, reduces complexity, or matches an
  established owner pattern.
- Keep the smallest public surface that satisfies the contract.

---

## Repo Surface Boundaries

### Documentation and SSOT

- SSOT docs live under [Docs Index](../../../docs/README.md) and are registered in
  [docs metadata registry](../../../docs/_meta/registry.toml).
- Governed SSOT markdown uses the metadata block defined in
  [Document Metadata](../metadata/document-metadata.md).
- Docs build output belongs under `var/`.

### Package Metadata and Dependency Policy

- Package metadata policy lives in
  [Package Metadata Policy](../../../docs/guides/reference/package-metadata-policy.md).
- Optional dependencies use project optional-dependency helpers and extras metadata.
- Extras are MECE; `all` is derived from concrete extras.
- Do not hand-reorder pyproject metadata; use the owner command from
  [SSOT Reference Map](../reference/ssot-reference-map.md).

### CLI Conventions and Config Precedence

- Public command guidance converges on `di-effect ...`.
- CLI policy lives in
  [CLI Config Precedence](../../../docs/guides/reference/cli-config-precedence.md).
- Shared options and precedence are owned by shared CLI utilities.
- Do not add public direct-module or root-script invocation guidance.
