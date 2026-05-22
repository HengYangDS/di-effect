# SSOT Reference Map

Stable, high-value pointers for policies and registries referenced in this guide.

Note: This appendix is distinct from the SSOT metadata Reference map field. Metadata Reference map
points to the domain map (or the parent document for split sections).

---

## Contract

| Field     | Resolution                                                                                                                  |
| --------- | --------------------------------------------------------------------------------------------------------------------------- |
| Authority | [rules/guidelines.md](../../guidelines.md), [docs/README.md](../../../docs/README.md), and each linked SSOT/config/runbook. |
| Trigger   | A guideline needs a stable pointer to an owner path, runbook id, registry, policy payload, or package contract.             |
| Action    | Use this map as reference-only routing; update the linked owner first when a fact changes.                                  |
| Evidence  | Guideline link check, bundle check, registry/catalog gates when docs move, and the owner gate for changed payloads.         |
| Stop      | Stale pointer, appendix text replacing owner payload, unregistered doc move, or command/config fact without owning policy.  |

---

## Canonical Pointers

- SSOT root: [`docs/`](../../../docs/README.md)
- [ADR-032 Python Portability Boundary][ref-1]
- Package Metadata Policy: [`docs/guides/reference/package-metadata-policy.md`][ref-2]
- CLI Config Precedence: [`docs/guides/reference/cli-config-precedence.md`][ref-3]
- Runbook Registry: [`docs/guides/reference/runbook-registry.md`][ref-4]
- Module layout check:
  [RUN-95](../../../docs/guides/reference/runbook-registry.md#code-quality-local)
  (`di-effect repo check layout module-layout`; [`module_layout.py`][ref-5])
- Autonomy defaults registry: [`rules/agents/autonomy.md`](../../agents/autonomy.md)
- Ecosystem Plan (tier boundaries): [`docs/planning/archive/eco-001-ecosystem-plan.md`][ref-6]
- REGISTRY: [`docs/operations/registry-guide.md`](../../../docs/operations/registry-guide.md)
- Design Style Guide: [`docs/guides/design/design-style-guide.md`][ref-7]
- TypeVar registry: [`packages/di-effect-core/src/di_effect_core/types.py`][ref-8]

---

## Policy Details

### Python Runtime Boundary

- Python runtime floor: 3.12.
- Retired namespace guard: `di_effect_foundation` imports and source directories are forbidden.
- Map backend selection: `di_effect_core.runtime.maps.backend`.
- Value-object standard: direct `attrs` imports with package-local dependency declarations.
- Stdlib APIs: import Python 3.12 modules directly (`functools`, `contextlib`, `datetime`,
  `importlib.metadata`, `importlib.resources`, `pathlib`, `shlex`, `tomllib`, `zoneinfo`).
- Typing extensions: `typing_extensions` where runtime or static contracts require it.
- Process execution compat: use `di_effect_tooling.process.commands.execution.run.run_command` on
  repo Python surfaces; use `stdout/stderr=subprocess.PIPE` plus `universal_newlines=True` in
  self-contained hooks/tests that cannot rely on repo imports.

### SSOT Lint Rules

- No CJK in SSOT docs.
- Do not use `<br>`, trailing `\\`, or unseparated thematic breaks.
- Keep heading levels consistent; tables require valid separators and 2-9 columns; escape `\\|` in
  table cells.
- No BOM; UTF-8 only.

### SSOT Metadata Checks

- [SSOT-26](../../../docs/guides/reference/runbook-registry.md#ssot-checks-direct) (metadata
  fields).
- [SSOT-03](../../../docs/guides/reference/runbook-registry.md#ssot-checks-direct) (REGISTRY).
- [SSOT-09](../../../docs/guides/reference/runbook-registry.md#ssot-checks-direct) (doc counts).

### Package Metadata

- Build system: `hatchling`.
- `requires-python`: `>=3.12,<3.15`.
- Wheel targets: `include = ["/src/<module>"]`, `sources = ["src"]`.

### Dependency Import Policy

- [SSOT-16](../../../docs/guides/reference/runbook-registry.md#ssot-checks-direct) (internal imports
  require declared pyproject deps).

### TypeVar Registry Policy

- [SSOT-13](../../../docs/guides/reference/runbook-registry.md#ssot-checks-direct) (central TypeVar
  registry).

### Persistent Map Implementation

- `pyrsistent` (structural sharing, used for immutable complex data).

### Optional Dependency Helpers and Updates

- Helpers: `optional()` and `require_optional`.
- Requirement updates:
  [RUN-61](../../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)/
  [RUN-62](../../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync)/
  [RUN-63](../../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync).

### CLI Shared Options and Prefix

- `apply_cli_options` includes `--config`, `--config-section`, `--log-json`.
- Env prefix derives from script path (per CLI policy).
- CLI policy: [SSOT-10](../../../docs/guides/reference/runbook-registry.md#ssot-checks-direct)
  (Typer required; argparse banned).

### Runbook Gate Map

- Policy gate: [RUN-01](../../../docs/guides/reference/runbook-registry.md#policy--quality-gates).
- Tests: [RUN-10](../../../docs/guides/reference/runbook-registry.md#tests).
- Fast iteration: [RUN-11](../../../docs/guides/reference/runbook-registry.md#tests) (no coverage,
  maxfail=1).
- Diff selection: [RUN-12](../../../docs/guides/reference/runbook-registry.md#tests).
- Matrix: [RUN-13](../../../docs/guides/reference/runbook-registry.md#tests) (3.12-3.14).
- Python 3.12 syntax:
  [RUN-06](../../../docs/guides/reference/runbook-registry.md#policy--quality-gates).
- Type check: [RUN-90](../../../docs/guides/reference/runbook-registry.md#code-quality-local)
  (mypy).
- Lint: [RUN-91](../../../docs/guides/reference/runbook-registry.md#code-quality-local) (ruff).
- Format: [RUN-92](../../../docs/guides/reference/runbook-registry.md#code-quality-local) (ruff
  format --check).
- Coverage: [RUN-94](../../../docs/guides/reference/runbook-registry.md#code-quality-local).
- Layout: [RUN-95](../../../docs/guides/reference/runbook-registry.md#code-quality-local) (module
  layout lint).

### Conditional Gates and Checks

- SSOT docs edits: [SSOT-01/02/03/09/18/19/25/26][ref-9] (or
  [RUN-01](../../../docs/guides/reference/runbook-registry.md#policy--quality-gates)).
- Dependencies/pyproject: [RUN-02..05][ref-10],
  [RUN-08](../../../docs/guides/reference/runbook-registry.md#policy--quality-gates); internal deps
  -> [SSOT-15/16](../../../docs/guides/reference/runbook-registry.md#ssot-checks-direct).
- Dependency sync helpers: [RUN-65/66/67][ref-11].
- CLI command/options: [SSOT-10/10A/10D/10E][ref-12];
  [RUN-37](../../../docs/guides/reference/runbook-registry.md#ops--tooling).
- Diff coverage gate:
  [RUN-07](../../../docs/guides/reference/runbook-registry.md#policy--quality-gates) (requires
  `coverage.json`).
- Mutation gate: [RUN-14](../../../docs/guides/reference/runbook-registry.md#tests) (mutmut).
- Repo hygiene: [RUN-50/51/52](../../../docs/guides/reference/runbook-registry.md#maintenance).
- Docs build: [RUN-16](../../../docs/guides/reference/runbook-registry.md#docs--publishing).

[ref-1]: ../../../docs/adr/accepted/adr-032-python-portability-boundary.md
[ref-10]: ../../../docs/guides/reference/runbook-registry.md#policy--quality-gates
[ref-11]: ../../../docs/guides/reference/runbook-registry.md#dependency--tooling-sync
[ref-12]: ../../../docs/guides/reference/runbook-registry.md#ssot-checks-direct
[ref-2]: ../../../docs/guides/reference/package-metadata-policy.md
[ref-3]: ../../../docs/guides/reference/cli-config-precedence.md
[ref-4]: ../../../docs/guides/reference/runbook-registry.md
[ref-5]: ../../../packages/di-effect-tooling/src/di_effect_tooling/repo/policy/checks/cli/layout/module_layout.py
[ref-6]: ../../../docs/planning/archive/eco-001-ecosystem-plan.md
[ref-7]: ../../../docs/guides/design/design-style-guide.md
[ref-8]: ../../../packages/di-effect-core/src/di_effect_core/types.py
[ref-9]: ../../../docs/guides/reference/runbook-registry.md#ssot-checks-direct
